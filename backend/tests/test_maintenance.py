import io

import pytest

from app.extensions import db
from app.models import Image, MaintenanceTask, User
from test_inspections import create, person, photo_bytes


@pytest.fixture
def client(app):
    return app.test_client()


@pytest.fixture
def engineer(client):
    return person(client, "engineer")


@pytest.fixture
def officer(client):
    return person(client, "officer")


def reviewed(client, headers, outcome="maintenance_required"):
    item = create(client, headers)
    body = {"outcome": outcome, "remarks": "ok"}
    client.patch(f"/api/inspections/{item['id']}/review", json=body, headers=headers)
    return item


def new_task(client, headers, item, **extra):
    return client.post("/api/maintenance", json={"inspection_id": item["id"], **extra}, headers=headers)


def photo(client, headers, task_id, content=None):
    data = {"photo": (io.BytesIO(content or photo_bytes()), "repair.jpg")}
    return client.post(f"/api/maintenance/{task_id}/images", data=data, headers=headers,
                       content_type="multipart/form-data")


def status(client, headers, task_id, **body):
    return client.patch(f"/api/maintenance/{task_id}/status", json=body, headers=headers)


def test_create_task_from_reviewed_inspection(client, engineer):
    item = reviewed(client, engineer[1])
    response = new_task(client, engineer[1], item, instructions="  Fill and seal  ")
    assert response.status_code == 201
    task = response.get_json()["data"]
    assert task["status"] == "pending" and task["officer"] is None
    assert task["reference_code"].startswith("MT-") and task["instructions"] == "Fill and seal"
    assert task["inspection"]["id"] == item["id"]
    assert [h["to_status"] for h in task["history"]] == ["pending"]
    assert task["allowed_actions"] == ["assign", "edit", "cancel"]


def test_cannot_create_without_a_reviewed_repair_inspection(client, engineer):
    plain = create(client, engineer[1])
    assert new_task(client, engineer[1], plain).get_json()["error"]["code"] == "not_reviewed"
    closed = reviewed(client, engineer[1], "no_action")
    assert new_task(client, engineer[1], closed).get_json()["error"]["code"] == "no_repair_needed"
    assert new_task(client, engineer[1], {"id": 999}).status_code == 404


def test_one_open_task_per_inspection_and_roles(client, engineer, officer):
    item = reviewed(client, engineer[1])
    assert new_task(client, officer[1], item).status_code == 403
    _, admin = person(client, "admin")
    assert new_task(client, admin, item).status_code == 403
    assert new_task(client, engineer[1], item).status_code == 201
    assert new_task(client, engineer[1], item).get_json()["error"]["code"] == "task_exists"
    assert new_task(client, engineer[1], reviewed(client, engineer[1]), due_date="2000-01-01").status_code == 422


def test_task_codes_never_clash_with_existing_ones(client, engineer):
    old = reviewed(client, engineer[1])
    db.session.add(MaintenanceTask(reference_code="MT-2026-0005", inspection_id=old["id"],
                                   created_by=engineer[0].id, status="completed"))
    db.session.commit()
    item = reviewed(client, engineer[1])
    code = new_task(client, engineer[1], item).get_json()["data"]["reference_code"]
    assert code == "MT-2026-0006"


def test_assign_reassign_and_officer_visibility(client, engineer, officer):
    other, other_headers = person(client, "officer", "second@example.com")
    item = reviewed(client, engineer[1])
    task = new_task(client, engineer[1], item).get_json()["data"]
    url = f"/api/maintenance/{task['id']}"

    assert client.put(url, json={"assigned_to": engineer[0].id}, headers=engineer[1]).status_code == 422
    assert client.put(url, json={}, headers=engineer[1]).status_code == 422
    assert client.get(url, headers=officer[1]).status_code == 403

    done = client.put(url, json={"assigned_to": officer[0].id, "priority": "urgent"},
                      headers=engineer[1]).get_json()["data"]
    assert done["status"] == "assigned" and done["priority"] == "urgent"
    assert done["officer"]["id"] == officer[0].id and done["approver"]["id"] == engineer[0].id
    assert done["allowed_actions"] == ["reassign", "edit", "cancel"]

    mine = client.get("/api/maintenance", headers=officer[1]).get_json()
    assert mine["meta"]["total"] == 1
    assert client.get("/api/maintenance", headers=other_headers).get_json()["data"] == []
    assert client.get(url, headers=officer[1]).get_json()["data"]["allowed_actions"] == ["start"]

    moved = client.put(url, json={"assigned_to": other.id}, headers=engineer[1]).get_json()["data"]
    assert moved["officer"]["id"] == other.id and moved["status"] == "assigned"
    assert moved["history"][-1]["note"].startswith("Reassigned")
    assert client.get(url, headers=officer[1]).status_code == 403


def test_full_repair_flow(client, engineer, officer):
    item = reviewed(client, engineer[1])
    task_id = new_task(client, engineer[1], item, assigned_to=officer[0].id).get_json()["data"]["id"]
    url = f"/api/maintenance/{task_id}"

    assert status(client, engineer[1], task_id, status="in_progress").status_code == 403
    assert status(client, officer[1], task_id, status="completed", repair_remarks="x").get_json()["error"]["code"] == "invalid_transition"
    assert status(client, officer[1], task_id, status="cancelled", note="no").status_code == 403
    started = status(client, officer[1], task_id, status="in_progress").get_json()["data"]
    assert started["allowed_actions"] == ["add_photo", "complete"]

    assert status(client, officer[1], task_id, status="completed").status_code == 422
    early = status(client, officer[1], task_id, status="completed", repair_remarks="Patched")
    assert early.get_json()["error"]["code"] == "photo_required"

    added = photo(client, officer[1], task_id)
    assert added.status_code == 201
    image = added.get_json()["data"]["images"][0]
    assert image["kind"] == "post_repair"
    assert client.get(image["url"], headers=officer[1]).status_code == 200

    done = status(client, officer[1], task_id, status="completed", repair_remarks="  Patched and sealed ")
    data = done.get_json()["data"]
    assert data["status"] == "completed" and data["repair_remarks"] == "Patched and sealed"
    assert data["completed_at"] and data["allowed_actions"] == []
    assert [h["to_status"] for h in data["history"]] == ["pending", "assigned", "in_progress", "completed"]
    assert data["history"][2]["user"]["id"] == officer[0].id

    assert client.put(url, json={"priority": "low"}, headers=engineer[1]).get_json()["error"]["code"] == "task_closed"
    assert status(client, engineer[1], task_id, status="cancelled", note="late").status_code == 409
    assert photo(client, officer[1], task_id).get_json()["error"]["code"] == "not_in_progress"
    # A finished task frees the inspection for a new request.
    assert new_task(client, engineer[1], item).status_code == 201


def test_cancel_needs_a_reason_and_frees_the_inspection(client, engineer, officer):
    item = reviewed(client, engineer[1])
    task_id = new_task(client, engineer[1], item, assigned_to=officer[0].id).get_json()["data"]["id"]
    assert status(client, engineer[1], task_id, status="cancelled").status_code == 422
    cancelled = status(client, engineer[1], task_id, status="cancelled", note="Duplicate")
    assert cancelled.get_json()["data"]["status"] == "cancelled"
    assert status(client, officer[1], task_id, status="in_progress").get_json()["error"]["code"] == "invalid_transition"
    assert new_task(client, engineer[1], item).status_code == 201


def test_cannot_reassign_after_work_started(client, engineer, officer):
    other, _ = person(client, "officer", "second@example.com")
    item = reviewed(client, engineer[1])
    task_id = new_task(client, engineer[1], item, assigned_to=officer[0].id).get_json()["data"]["id"]
    status(client, officer[1], task_id, status="in_progress")
    r = client.put(f"/api/maintenance/{task_id}", json={"assigned_to": other.id}, headers=engineer[1])
    assert r.get_json()["error"]["code"] == "in_progress"
    assert client.put(f"/api/maintenance/{task_id}", json={"priority": "low"}, headers=engineer[1]).status_code == 200


def test_photo_rules(app, client, engineer, officer):
    item = reviewed(client, engineer[1])
    task_id = new_task(client, engineer[1], item, assigned_to=officer[0].id).get_json()["data"]["id"]
    assert photo(client, officer[1], task_id).get_json()["error"]["code"] == "not_in_progress"
    status(client, officer[1], task_id, status="in_progress")
    assert photo(client, officer[1], task_id, b"GIF89a").status_code == 415
    _, stranger = person(client, "officer", "second@example.com")
    assert photo(client, stranger, task_id).status_code == 403
    for number in range(5):
        assert photo(client, officer[1], task_id, photo_bytes(640 + number, 480)).status_code == 201
    assert photo(client, officer[1], task_id).get_json()["error"]["code"] == "too_many_photos"
    assert Image.query.filter_by(task_id=task_id).count() == 5


def test_list_filters(client, engineer, officer):
    first = reviewed(client, engineer[1])
    second = reviewed(client, engineer[1])
    a = new_task(client, engineer[1], first, priority="high").get_json()["data"]
    b = new_task(client, engineer[1], second, priority="low", assigned_to=officer[0].id).get_json()["data"]

    def listed(query):
        return client.get(f"/api/maintenance{query}", headers=engineer[1]).get_json()

    assert listed("")["meta"]["total"] == 2
    assert [t["id"] for t in listed("?status=pending")["data"]] == [a["id"]]
    assert [t["id"] for t in listed("?priority=high")["data"]] == [a["id"]]
    assert [t["id"] for t in listed(f"?assigned_to={officer[0].id}")["data"]] == [b["id"]]
    assert listed(f"?q={b['reference_code']}")["meta"]["total"] == 1
    assert client.get("/api/maintenance?status=done", headers=engineer[1]).status_code == 422
    assert client.get("/api/maintenance").status_code == 401
