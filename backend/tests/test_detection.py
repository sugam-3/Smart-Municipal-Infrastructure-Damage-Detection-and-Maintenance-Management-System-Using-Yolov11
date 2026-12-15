import pytest

from app.extensions import db
from app.models import Detection, DetectionRun, Inspection, MaintenanceTask
from app.services.severity import highest, rule_severity
from test_inspections import ROAD, create, person, photo_bytes, send


@pytest.fixture
def client(app):
    return app.test_client()


@pytest.fixture
def engineer(client):
    return person(client, "engineer")


def detections(client, headers, inspection_id):
    return client.get(f"/api/inspections/{inspection_id}/detections", headers=headers)


def test_pothole_bands():
    # 1000 x 1000 photo: 100x100 is 1%, 200x200 is 4%, 300x300 is 9%, 500x500 is 25%.
    sizes = {100: "Low", 200: "Medium", 300: "High", 500: "Critical"}
    for side, level in sizes.items():
        assert rule_severity("Pothole", (0, 0, side, side), 1000, 1000) == level


def test_crack_bands_use_longer_side():
    assert rule_severity("Road Crack", (0, 0, 100, 10), 1000, 1000) == "Low"
    assert rule_severity("Road Crack", (0, 0, 300, 10), 1000, 1000) == "Medium"
    assert rule_severity("Road Crack", (0, 0, 10, 600), 1000, 1000) == "High"
    assert rule_severity("Building Crack", (0, 0, 100, 10), 1000, 1000) == "Medium"
    assert rule_severity("Bridge Crack", (0, 0, 600, 10), 1000, 1000) == "Critical"
    assert highest(["Low", "High", "Medium"]) == "High" and highest([]) is None


def test_creating_an_inspection_runs_detection(client, engineer):
    item = create(client, engineer[1])
    assert item["status"] == "completed"
    body = detections(client, engineer[1], item["id"]).get_json()["data"]
    assert body["status"] == "completed" and body["is_simulated"] is True
    assert body["provider"] == "mock" and body["image"]["id"] == item["images"][0]["id"]
    for found in body["detections"]:
        box = found["bbox"]
        assert found["class_name"] in ("Pothole", "Road Crack")
        assert 0 <= box["x1"] < box["x2"] <= body["image"]["width"]
        assert 0 <= box["y1"] < box["y2"] <= body["image"]["height"]
        assert found["severity_source"] == "rule"
    if body["detections"]:
        assert item["overall_severity"] == highest(d["severity"] for d in body["detections"])


def test_same_photo_gives_same_result_and_category_picks_classes(client, engineer):
    photo = photo_bytes(800, 600)
    first = send(client, engineer[1], ROAD, photo).get_json()["data"]
    second = send(client, engineer[1], ROAD, photo).get_json()["data"]
    a = detections(client, engineer[1], first["id"]).get_json()["data"]["detections"]
    b = detections(client, engineer[1], second["id"]).get_json()["data"]["detections"]
    strip = lambda rows: [(r["class_name"], r["confidence"], r["bbox"]) for r in rows]
    assert strip(a) == strip(b)

    seen = set()
    for number in range(12):
        item = send(client, engineer[1], {**ROAD, "category": "bridge"},
                    photo_bytes(640 + number * 8, 480)).get_json()["data"]
        rows = detections(client, engineer[1], item["id"]).get_json()["data"]["detections"]
        seen |= {r["class_name"] for r in rows}
    assert seen == {"Bridge Crack"}


def test_no_damage_mode(app, client, engineer):
    app.config["MOCK_DETECTION_MODE"] = "no_damage"
    item = create(client, engineer[1])
    assert (item["status"], item["detection_status"]) == ("completed", "no_damage")
    assert item["overall_severity"] is None
    assert detections(client, engineer[1], item["id"]).get_json()["data"]["detections"] == []


def test_failed_mode_then_retry(app, client, engineer):
    app.config["MOCK_DETECTION_MODE"] = "failed"
    item = create(client, engineer[1])
    assert (item["status"], item["detection_status"]) == ("failed", "failed")
    body = detections(client, engineer[1], item["id"]).get_json()["data"]
    assert body["status"] == "failed" and "Simulated" in body["error"]

    url = f"/api/inspections/{item['id']}"
    app.config["MOCK_DETECTION_MODE"] = "normal"
    retried = client.post(f"{url}/detect", headers=engineer[1])
    assert retried.status_code == 200 and retried.get_json()["data"]["status"] == "completed"
    assert db.session.get(Inspection, item["id"]).status == "completed"
    assert DetectionRun.query.filter_by(inspection_id=item["id"]).count() == 2
    again = client.post(f"{url}/detect", headers=engineer[1])
    assert again.get_json()["error"]["code"] == "already_detected"


def test_detect_permissions(client, engineer):
    item = create(client, engineer[1])
    url = f"/api/inspections/{item['id']}/detect"
    _, other = person(client, "engineer", "other@example.com")
    assert client.post(url, headers=other).status_code == 403
    _, officer = person(client, "officer")
    assert client.post(url, headers=officer).status_code == 403
    assert detections(client, officer, item["id"]).status_code == 403
    assert client.post(url).status_code == 401
    assert client.post("/api/inspections/999/detect", headers=engineer[1]).status_code == 404


def test_officer_reads_detections_for_own_task(client, engineer):
    item = create(client, engineer[1])
    officer, headers = person(client, "officer")
    db.session.add(MaintenanceTask(
        reference_code="MT-T-1", inspection_id=item["id"], created_by=engineer[0].id,
        assigned_to=officer.id, status="assigned",
    ))
    db.session.commit()
    assert detections(client, headers, item["id"]).status_code == 200


def test_inspection_without_photo_cannot_be_analysed(client, engineer):
    item = create(client, engineer[1])
    from app.models import Image
    Detection.query.delete()
    DetectionRun.query.delete()
    Image.query.delete()
    db.session.get(Inspection, item["id"]).status = "submitted"
    db.session.commit()
    response = client.post(f"/api/inspections/{item['id']}/detect", headers=engineer[1])
    assert response.get_json()["error"]["code"] == "no_photo"
    assert detections(client, engineer[1], item["id"]).status_code == 404
