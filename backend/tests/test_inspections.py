import io

import cv2
import numpy as np
import pytest

from app.extensions import db
from app.models import DetectionRun, Image, Inspection, MaintenanceTask
from test_users import add_user, sign_in

ROAD = {
    "category": "road",
    "latitude": 27.7041234567,
    "longitude": 85.3145,
    "location_source": "gps",
    "gps_accuracy_m": 6.5,
    "ward_no": 11,
    "address": "  New Road  ",
}


def photo_bytes(width=640, height=480, ext=".jpg"):
    picture = np.full((height, width, 3), 120, np.uint8)
    return cv2.imencode(ext, picture)[1].tobytes()


def send(client, headers, fields, photo=None, name="damage.jpg"):
    """POST an inspection the way the app does: form fields plus one file."""
    data = {k: str(v) for k, v in fields.items()}
    data["photo"] = (io.BytesIO(photo_bytes() if photo is None else photo), name)
    return client.post(
        "/api/inspections", data=data, headers=headers, content_type="multipart/form-data"
    )


@pytest.fixture
def client(app):
    return app.test_client()


def person(client, role, email=None):
    user = add_user(role, email)
    return user, sign_in(client, user)


@pytest.fixture
def engineer(client):
    return person(client, "engineer")


def create(client, headers, **changes):
    response = send(client, headers, {**ROAD, **changes})
    assert response.status_code == 201, response.get_json()
    return response.get_json()["data"]


def set_status(inspection_id, status):
    """Stands in for detection, which arrives in a later step."""
    db.session.get(Inspection, inspection_id).status = status
    db.session.commit()


def test_create(client, engineer):
    user, headers = engineer
    data = create(client, headers, captured_at="2026-01-05T10:00:00+05:45")
    assert data["reference_code"].startswith("INS-")
    assert data["reference_code"].endswith(f"{data['id']:04d}")
    assert data["status"] == "completed"  # detection runs during creation
    assert data["detection_status"] in ("damage_found", "no_damage")
    assert data["latitude"] == 27.704123
    assert data["address"] == "New Road"
    assert data["captured_at"] == "2026-01-05T04:15:00+00:00"
    assert data["engineer"]["id"] == user.id
    assert data["can_edit"] and data["can_review"]


@pytest.mark.parametrize("role", ["officer", "admin"])
def test_only_engineers_create(client, role):
    _, headers = person(client, role)
    assert send(client, headers, ROAD).status_code == 403


@pytest.mark.parametrize(
    "changes",
    [
        {"category": "tunnel"},
        {"latitude": 91},
        {"ward_no": 0},
        {"location_source": "guess"},
        {"captured_at": "2999-01-01T00:00:00Z"},
        {"engineer_id": 1},
        {"status": "reviewed"},
    ],
)
def test_bad_input_is_refused(client, engineer, changes):
    response = send(client, engineer[1], {**ROAD, **changes})
    assert response.status_code == 422


def test_retry_does_not_duplicate(client, engineer):
    body = {**ROAD, "client_request_id": "6f1c2a9e-0000-4000-8000-000000000001"}
    first = send(client, engineer[1], body)
    second = send(client, engineer[1], body)
    assert (first.status_code, second.status_code) == (201, 200)
    assert first.get_json()["data"]["id"] == second.get_json()["data"]["id"]
    assert Inspection.query.count() == 1
    _, other = person(client, "engineer", "other@example.com")
    assert send(client, other, body).status_code == 409


def test_list_filters(client, engineer):
    _, headers = engineer
    create(client, headers)
    create(client, headers, category="bridge", ward_no=4, address="Bagmati bridge")
    _, other = person(client, "engineer", "other@example.com")
    create(client, other, category="building")

    def listed(query):
        return client.get(f"/api/inspections{query}", headers=headers).get_json()

    assert listed("")["meta"]["total"] == 3
    assert listed("?mine=true")["meta"]["total"] == 2
    assert [i["category"] for i in listed("?category=bridge")["data"]] == ["bridge"]
    assert listed("?ward_no=4")["meta"]["total"] == 1
    assert listed("?q=bagmati")["meta"]["total"] == 1
    page = listed("?per_page=2&page=2")
    assert len(page["data"]) == 1 and page["meta"]["pages"] == 2


def test_engineers_see_all_but_edit_their_own(client, engineer):
    item = create(client, engineer[1])
    _, other = person(client, "engineer", "other@example.com")
    url = f"/api/inspections/{item['id']}"
    assert client.get(url, headers=other).get_json()["data"]["can_edit"] is False
    assert client.put(url, json={"ward_no": 2}, headers=other).status_code == 403
    assert client.delete(url, headers=other).status_code == 403
    changed = client.put(url, json={"ward_no": 2}, headers=engineer[1])
    assert changed.get_json()["data"]["ward_no"] == 2


def test_new_location_needs_all_fields(client, engineer):
    url = f"/api/inspections/{create(client, engineer[1])['id']}"
    assert client.put(url, json={"latitude": 27.7}, headers=engineer[1]).status_code == 422
    moved = {"latitude": 27.7, "longitude": 85.3, "location_source": "manual"}
    data = client.put(url, json=moved, headers=engineer[1]).get_json()["data"]
    assert data["location_source"] == "manual" and data["gps_accuracy_m"] is None


def test_category_is_locked_after_detection(client, engineer):
    user, headers = engineer
    item = create(client, headers)
    image = Image(
        inspection_id=item["id"], kind="inspection", file_path="t/a.jpg",
        mime_type="image/jpeg", size_bytes=1, width=10, height=10,
        sha256="0" * 64, uploaded_by=user.id,
    )
    run = DetectionRun(
        inspection_id=item["id"], image=image, provider="mock", model_name="mock",
        model_version="1.0", is_simulated=True, status="completed",
    )
    db.session.add_all([image, run])
    db.session.commit()
    url = f"/api/inspections/{item['id']}"
    response = client.put(url, json={"category": "bridge"}, headers=headers)
    assert response.get_json()["error"]["code"] == "category_locked"


def test_review(client, engineer):
    item = create(client, engineer[1])
    url = f"/api/inspections/{item['id']}"
    decision = {"outcome": "maintenance_required"}

    set_status(item["id"], "submitted")
    early = client.patch(f"{url}/review", json=decision, headers=engineer[1])
    assert early.get_json()["error"]["code"] == "not_ready"

    set_status(item["id"], "completed")
    closing = client.patch(f"{url}/review", json={"outcome": "no_action"}, headers=engineer[1])
    assert closing.status_code == 422  # a reason is required

    done = client.patch(f"{url}/review", json=decision, headers=engineer[1])
    data = done.get_json()["data"]
    assert data["status"] == "reviewed" and data["reviewer"]["id"] == engineer[0].id
    assert client.patch(f"{url}/review", json=decision, headers=engineer[1]).status_code == 409
    assert client.put(url, json={"ward_no": 2}, headers=engineer[1]).status_code == 409
    assert client.delete(url, headers=engineer[1]).status_code == 409


def test_delete_hides_but_keeps_the_row(client, engineer):
    item = create(client, engineer[1])
    url = f"/api/inspections/{item['id']}"
    assert client.delete(url, headers=engineer[1]).status_code == 200
    assert client.get(url, headers=engineer[1]).status_code == 404
    assert client.get("/api/inspections", headers=engineer[1]).get_json()["data"] == []
    assert db.session.get(Inspection, item["id"]).deleted_at is not None


def test_officer_sees_only_assigned_work(client, engineer):
    item = create(client, engineer[1])
    officer, headers = person(client, "officer")
    url = f"/api/inspections/{item['id']}"
    assert client.get("/api/inspections", headers=headers).status_code == 403
    assert client.get(url, headers=headers).status_code == 403

    db.session.add(MaintenanceTask(
        reference_code="MT-T-1", inspection_id=item["id"], created_by=engineer[0].id,
        assigned_to=officer.id, status="assigned",
    ))
    db.session.commit()
    data = client.get(url, headers=headers).get_json()["data"]
    assert data["tasks"][0]["reference_code"] == "MT-T-1"
    assert not data["can_edit"] and not data["can_review"]
    assert client.put(url, json={"ward_no": 2}, headers=headers).status_code == 403

    _, admin = person(client, "admin")
    assert client.delete(url, headers=admin).get_json()["error"]["code"] == "has_tasks"
