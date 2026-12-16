from datetime import timedelta

import pytest

from app.extensions import db
from app.models import MaintenanceTask
from app.utils.time import utcnow
from test_inspections import ROAD, create, person, photo_bytes, send
from test_maintenance import new_task, photo, reviewed, status
from test_users import add_user


@pytest.fixture
def client(app):
    return app.test_client()


@pytest.fixture
def engineer(client):
    return person(client, "engineer")


def get(client, headers, name):
    return client.get(f"/api/dashboard/{name}", headers=headers)


def test_each_dashboard_is_for_its_roles(client, engineer):
    officer, admin = person(client, "officer"), person(client, "admin")
    assert get(client, engineer[1], "engineer").status_code == 200
    assert get(client, admin[1], "engineer").status_code == 200
    assert get(client, officer[1], "engineer").status_code == 403
    assert get(client, officer[1], "maintenance").status_code == 200
    assert get(client, engineer[1], "maintenance").status_code == 403
    assert get(client, admin[1], "admin").status_code == 200
    assert get(client, engineer[1], "admin").status_code == 403
    assert get(client, officer[1], "admin").status_code == 403
    assert client.get("/api/dashboard/admin").status_code == 401


def test_engineer_dashboard_counts(client, engineer):
    empty = get(client, engineer[1], "engineer").get_json()["data"]
    assert empty["stats"]["awaiting_review"] == 0 and empty["review_queue"] == []

    first, second = create(client, engineer[1]), create(client, engineer[1], ward_no=2)
    _, other = person(client, "engineer", "other@example.com")
    data = get(client, other, "engineer").get_json()["data"]
    assert data["stats"]["inspections_this_month"] == 2
    assert data["stats"]["my_inspections_this_month"] == 0
    assert data["stats"]["awaiting_review"] == 2
    assert [i["id"] for i in data["review_queue"]] == [second["id"], first["id"]]

    client.patch(f"/api/inspections/{first['id']}/review",
                 json={"outcome": "maintenance_required"}, headers=engineer[1])
    data = get(client, engineer[1], "engineer").get_json()["data"]
    assert data["stats"]["awaiting_review"] == 1
    assert [i["id"] for i in data["review_queue"]] == [second["id"]]
    assert len(data["recent"]) == 2 and data["stats"]["my_inspections_this_month"] == 2

    new_task(client, engineer[1], first)
    assert get(client, engineer[1], "engineer").get_json()["data"]["stats"]["tasks_pending_assignment"] == 1


def test_failed_detection_counts_as_needing_attention(app, client, engineer):
    app.config["MOCK_DETECTION_MODE"] = "failed"
    create(client, engineer[1])
    data = get(client, engineer[1], "engineer").get_json()["data"]
    assert data["stats"]["awaiting_review"] == 1 and data["review_queue"][0]["status"] == "failed"


def test_maintenance_dashboard_follows_the_work(client, engineer):
    officer, oh = person(client, "officer")
    item = reviewed(client, engineer[1])
    task_id = new_task(client, engineer[1], item, assigned_to=officer.id).get_json()["data"]["id"]
    stats = lambda: get(client, oh, "maintenance").get_json()["data"]

    data = stats()
    assert data["stats"] == {"assigned": 1, "in_progress": 0, "completed_this_month": 0, "overdue": 0}
    assert [t["id"] for t in data["next_up"]] == [task_id]

    status(client, oh, task_id, status="in_progress")
    task = db.session.get(MaintenanceTask, task_id)
    task.due_date = (utcnow() - timedelta(days=3)).date()
    db.session.commit()
    assert stats()["stats"]["in_progress"] == 1 and stats()["stats"]["overdue"] == 1

    photo(client, oh, task_id)
    status(client, oh, task_id, status="completed", repair_remarks="Done")
    data = stats()
    assert data["stats"] == {"assigned": 0, "in_progress": 0, "completed_this_month": 1, "overdue": 0}
    assert data["next_up"] == [] and [t["id"] for t in data["recently_completed"]] == [task_id]

    _, stranger = person(client, "officer", "second@example.com")
    assert get(client, stranger, "maintenance").get_json()["data"]["stats"]["completed_this_month"] == 0


def test_admin_dashboard(client, engineer):
    admin = person(client, "admin")
    add_user("officer", "o@example.com")
    add_user(None, "new@example.com", "pending")
    send(client, engineer[1], {**ROAD, "ward_no": 4}, photo_bytes(650, 480))
    send(client, engineer[1], {**ROAD, "ward_no": 4, "category": "bridge"}, photo_bytes(660, 480))
    send(client, engineer[1], {k: v for k, v in {**ROAD, "category": "building"}.items() if k != "ward_no"},
         photo_bytes(670, 480))
    item = reviewed(client, engineer[1])
    new_task(client, engineer[1], item)

    data = get(client, admin[1], "admin").get_json()["data"]
    assert data["users"]["active_by_role"] == {"engineer": 1, "officer": 1, "admin": 1}
    assert data["users"]["pending_approval"] == 1
    inspections = data["inspections"]
    assert inspections["total"] == 4
    assert inspections["by_category"] == {"road": 2, "bridge": 1, "building": 1}
    assert sum(inspections["by_severity"].values()) == 4
    assert inspections["by_status"]["reviewed"] == 1 and inspections["no_ward"] == 1
    assert {w["ward_no"]: w["inspections"] for w in data["wards"]} == {4: 2, 11: 1}
    assert data["tasks"]["by_status"]["pending"] == 1
    assert data["reports"]["inspections_with_reports"] == 4
    assert len(data["trend"]) == 6 and data["trend"][-1]["inspections"] == 4
    assert data["trend"][-1]["month"] == utcnow().strftime("%Y-%m")
    assert data["recent_activity"][0]["action"] and data["recent_activity"][0]["actor"]
    assert data["system"] == {"detection_provider": "mock", "detection_is_simulated": True}
