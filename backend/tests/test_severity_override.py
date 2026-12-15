import pytest

from app.extensions import db
from app.models import Detection, Inspection, MaintenanceTask
from test_inspections import create, person


@pytest.fixture
def client(app):
    return app.test_client()


@pytest.fixture
def engineer(client):
    return person(client, "engineer")


def first_detection(client, headers):
    """Make inspections until the mock finds damage (it is deterministic per photo)."""
    from test_inspections import ROAD, photo_bytes, send
    for n in range(20):
        item = send(client, headers, ROAD, photo_bytes(640 + n * 4, 480)).get_json()["data"]
        found = Detection.query.join(Detection.run).filter_by(inspection_id=item["id"]).first()
        if found:
            return item, found
    raise AssertionError("mock never found damage")


def other_level(detection):
    return "Critical" if detection.severity != "Critical" else "Low"


def test_override_records_who_why_and_updates_inspection(client, engineer):
    user, headers = engineer
    item, found = first_detection(client, headers)
    system = found.severity
    level = other_level(found)
    url = f"/api/detections/{found.id}/severity"

    assert client.patch(url, json={"severity": level}, headers=headers).status_code == 422
    assert client.patch(url, json={"severity": "Severe", "reason": "x" * 5},
                        headers=headers).status_code == 422
    assert client.patch(url, json={"severity": system, "reason": "same value"},
                        headers=headers).status_code == 422

    done = client.patch(url, json={"severity": level, "reason": "  Deep and wide  "},
                        headers=headers)
    data = done.get_json()["data"]
    assert data["severity"] == level and data["severity_source"] == "engineer"
    assert data["system_severity"] == system
    change = data["changes"][0]
    assert (change["old_severity"], change["new_severity"]) == (system, level)
    assert change["reason"] == "Deep and wide" and change["user"]["id"] == user.id

    detail = client.get(f"/api/inspections/{item['id']}", headers=headers).get_json()["data"]
    others = [d.severity for d in Detection.query.all() if d.run.inspection_id == item["id"]]
    assert detail["overall_severity"] == max(others, key=["Low", "Medium", "High", "Critical"].index)

    shown = client.get(f"/api/inspections/{item['id']}/detections", headers=headers)
    assert shown.get_json()["data"]["detections"][0]["severity_source"] == "engineer"
    back = client.patch(url, json={"severity": system, "reason": "Checked again"},
                        headers=headers).get_json()["data"]
    assert len(back["changes"]) == 2


def test_only_engineers_and_not_after_review(client, engineer):
    _, headers = engineer
    item, found = first_detection(client, headers)
    url = f"/api/detections/{found.id}/severity"
    body = {"severity": other_level(found), "reason": "Field check"}
    for role in ("officer", "admin"):
        _, other = person(client, role)
        assert client.patch(url, json=body, headers=other).status_code == 403
    assert client.patch(url, json=body).status_code == 401
    assert client.patch("/api/detections/999/severity", json=body,
                        headers=headers).status_code == 404

    db.session.get(Inspection, item["id"]).status = "reviewed"
    db.session.commit()
    assert client.patch(url, json=body, headers=headers).get_json()["error"]["code"] == "already_reviewed"


def test_officer_reads_only_own_task_detection(client, engineer):
    item, found = first_detection(client, engineer[1])
    officer, headers = person(client, "officer")
    assert client.get(f"/api/detections/{found.id}", headers=headers).status_code == 403
    db.session.add(MaintenanceTask(
        reference_code="MT-T-1", inspection_id=item["id"], created_by=engineer[0].id,
        assigned_to=officer.id, status="assigned",
    ))
    db.session.commit()
    assert client.get(f"/api/detections/{found.id}", headers=headers).status_code == 200


def test_old_run_cannot_be_changed(app, client, engineer):
    app.config["MOCK_DETECTION_MODE"] = "failed"
    item = create(client, engineer[1])
    app.config["MOCK_DETECTION_MODE"] = "normal"
    # Give the failed inspection a detection from an older run, then run again.
    from app.models import DetectionRun
    old = DetectionRun.query.filter_by(inspection_id=item["id"]).one()
    stale = Detection(run=old, class_name="Pothole", confidence=0.9, x1=1, y1=1, x2=50, y2=50,
                      severity="Low", system_severity="Low", severity_source="rule")
    db.session.add(stale)
    db.session.commit()
    client.post(f"/api/inspections/{item['id']}/detect", headers=engineer[1])
    r = client.patch(f"/api/detections/{stale.id}/severity",
                     json={"severity": "High", "reason": "late"}, headers=engineer[1])
    assert r.get_json()["error"]["code"] == "outdated_detection"
