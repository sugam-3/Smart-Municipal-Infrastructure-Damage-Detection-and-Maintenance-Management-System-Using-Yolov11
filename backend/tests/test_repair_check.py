"""Repair checks made when an officer completes a task."""
import io

import pytest

from app.extensions import db
from app.models import Image, MaintenanceTask
from app.services import repair_check
from test_inspections import ROAD, photo_bytes
from test_maintenance import client, engineer, new_task, officer, reviewed, status  # noqa: F401


def started(client, engineer, officer):
    item = reviewed(client, engineer[1])
    task_id = new_task(client, engineer[1], item, assigned_to=officer[0].id).get_json()["data"]["id"]
    assert status(client, officer[1], task_id, status="in_progress").status_code == 200
    return item, task_id


def add(client, headers, task_id, content=None, **place):
    data = {"photo": (io.BytesIO(content or photo_bytes(700, 500)), "repair.jpg"),
            **{k: str(v) for k, v in place.items()}}
    return client.post(f"/api/maintenance/{task_id}/images", data=data, headers=headers,
                       content_type="multipart/form-data")


def finish(client, headers, task_id):
    return status(client, headers, task_id, status="completed", repair_remarks="Patched").get_json()["data"]


def checks(task):
    return {c["key"]: c for c in task["verification"]["checks"]}


def test_near_photo_new_file_but_simulated_detector_needs_review(client, engineer, officer):
    item, task_id = started(client, engineer, officer)
    assert add(client, officer[1], task_id, latitude=ROAD["latitude"] + 0.0001,
               longitude=ROAD["longitude"], gps_accuracy_m=5).status_code == 201
    done = finish(client, officer[1], task_id)
    c = checks(done)
    assert c["place"]["status"] == "passed"
    assert c["new_photo"]["status"] == "passed"
    assert c["damage_gone"]["status"] == "not_available"
    assert done["verification"]["outcome"] == "needs_review" == done["verification_outcome"]


def test_far_photo_is_flagged(client, engineer, officer):
    item, task_id = started(client, engineer, officer)
    add(client, officer[1], task_id, latitude=ROAD["latitude"] + 0.01, longitude=ROAD["longitude"])
    done = finish(client, officer[1], task_id)
    assert checks(done)["place"]["status"] == "failed"
    assert done["verification"]["outcome"] == "flagged"


def test_no_location_is_unknown_not_a_pass(client, engineer, officer):
    item, task_id = started(client, engineer, officer)
    add(client, officer[1], task_id)
    done = finish(client, officer[1], task_id)
    assert checks(done)["place"]["status"] == "unknown"
    assert done["verification"]["outcome"] == "needs_review"


def test_original_photo_reused_is_flagged(client, engineer, officer):
    item, task_id = started(client, engineer, officer)
    original = Image.query.filter_by(inspection_id=item["id"], kind="inspection").one()
    copy = db.session.get(Image, original.id)
    add(client, officer[1], task_id)
    repair = Image.query.filter_by(task_id=task_id).one()
    repair.sha256 = copy.sha256  # the same file as the original
    db.session.commit()
    done = finish(client, officer[1], task_id)
    assert checks(done)["new_photo"]["status"] == "failed"
    assert done["verification"]["outcome"] == "flagged"


def test_location_fields_are_validated(client, engineer, officer):
    item, task_id = started(client, engineer, officer)
    assert add(client, officer[1], task_id, latitude=27.7).status_code == 422
    assert add(client, officer[1], task_id, latitude=95, longitude=85).status_code == 422


def test_verified_only_when_a_real_detector_finds_nothing(client, engineer, officer, monkeypatch):
    from app.detection.base import DetectionResult

    class Real:
        is_simulated = False
        def __init__(self, count):
            self.count = count
        def detect(self, path, category):
            found = [object()] * self.count
            return type("R", (), {"detections": found})()

    item, task_id = started(client, engineer, officer)
    add(client, officer[1], task_id, latitude=ROAD["latitude"], longitude=ROAD["longitude"])
    monkeypatch.setattr(repair_check, "get_provider", lambda: Real(0))
    done = finish(client, officer[1], task_id)
    assert checks(done)["damage_gone"]["status"] == "passed"
    assert done["verification"]["outcome"] == "verified"
    monkeypatch.setattr(repair_check, "get_provider", lambda: Real(2))
    again = client.post(f"/api/maintenance/{task_id}/verify", headers=engineer[1])
    assert again.status_code == 200
    data = again.get_json()["data"]
    assert checks(data)["damage_gone"]["status"] == "failed" and data["verification_outcome"] == "flagged"


def test_verify_again_rules(client, engineer, officer):
    item, task_id = started(client, engineer, officer)
    r = client.post(f"/api/maintenance/{task_id}/verify", headers=engineer[1])
    assert r.status_code == 409 and r.get_json()["error"]["code"] == "not_completed"
    assert client.post(f"/api/maintenance/{task_id}/verify", headers=officer[1]).status_code == 403


def test_list_rows_carry_the_outcome(client, engineer, officer):
    item, task_id = started(client, engineer, officer)
    add(client, officer[1], task_id)
    finish(client, officer[1], task_id)
    rows = client.get("/api/maintenance", headers=engineer[1]).get_json()["data"]
    assert rows[0]["verification_outcome"] == "needs_review"
