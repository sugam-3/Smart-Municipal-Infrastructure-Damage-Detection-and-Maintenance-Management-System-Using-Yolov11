"""Severity from millimetres, recomputing when the scale changes, and the priority score."""
import pytest

from app.extensions import db
from app.models import Detection
from app.services.rules import priority
from app.services.severity import evaluate, mm_severity
from test_measurement import mark
from test_reports import client, engineer  # noqa: F401
from test_severity_override import first_detection


@pytest.mark.parametrize("longer_mm,level", [
    (100, "Low"), (150, "Medium"), (299, "Medium"), (300, "High"), (599, "High"), (600, "Critical"),
])
def test_pothole_mm_bands(longer_mm, level):
    assert mm_severity("Pothole", (0, 0, longer_mm, 10), 1.0) == level


def test_crack_bands_and_floors():
    assert mm_severity("Road Crack", (0, 0, 400, 5), 1.0) == "Low"
    assert mm_severity("Road Crack", (0, 0, 500, 5), 1.0) == "Medium"
    assert mm_severity("Road Crack", (0, 0, 2000, 5), 1.0) == "High"
    assert mm_severity("Building Crack", (0, 0, 50, 5), 1.0) == "Medium"
    assert mm_severity("Bridge Crack", (0, 0, 1000, 5), 1.0) == "Critical"


def test_longer_side_and_scale_are_used():
    # 100 px tall box at 6 mm per px is 600 mm.
    assert mm_severity("Pothole", (0, 0, 10, 100), 6.0) == "Critical"


def test_evaluate_reports_its_basis():
    assert evaluate("Pothole", (0, 0, 100, 100), 1000, 1000)[1] == "photo_share"
    assert evaluate("Pothole", (0, 0, 100, 100), 1000, 1000, 2.0)[1] == "mm"


def test_scale_recomputes_system_severity_and_clearing_restores(client, engineer):
    _, headers = engineer
    item, found = first_detection(client, headers)
    before = found.severity
    # A huge scale makes every box very large; a tiny one makes them small.
    assert mark(client, headers, item, length_mm=10000).status_code == 200
    db.session.expire_all()
    rows = Detection.query.join(Detection.run).filter_by(inspection_id=item["id"]).all()
    assert all(d.system_severity == d.severity for d in rows)
    big = client.get(f"/api/inspections/{item['id']}", headers=headers).get_json()["data"]
    assert big["priority"]["basis"] == "mm"
    assert mark(client, headers, item, length_mm=10).status_code == 200
    db.session.expire_all()
    small = client.get(f"/api/inspections/{item['id']}", headers=headers).get_json()["data"]
    assert small["overall_severity"] in ("Low", "Medium")
    assert small["priority"]["score"] <= big["priority"]["score"]
    client.delete(f"/api/inspections/{item['id']}/calibration", headers=headers)
    db.session.expire_all()
    after = client.get(f"/api/inspections/{item['id']}", headers=headers).get_json()["data"]
    assert after["priority"]["basis"] == "photo_share"
    found = db.session.get(Detection, found.id)
    assert found.severity == before


def test_engineer_override_survives_a_scale_change(client, engineer):
    _, headers = engineer
    item, found = first_detection(client, headers)
    level = "Critical" if found.severity != "Critical" else "Low"
    r = client.patch(f"/api/detections/{found.id}/severity",
                     json={"severity": level, "reason": "checked on site"}, headers=headers)
    assert r.status_code == 200
    assert mark(client, headers, item, length_mm=10).status_code == 200
    db.session.expire_all()
    found = db.session.get(Detection, found.id)
    assert found.severity == level and found.severity_source == "engineer"


def test_priority_score_and_level(client, engineer):
    _, headers = engineer
    item, found = first_detection(client, headers)
    data = client.get(f"/api/inspections/{item['id']}", headers=headers).get_json()["data"]
    p = data["priority"]
    assert 0 <= p["score"] <= 100
    assert p["level"] == {"Low": "low", "Medium": "normal", "High": "high",
                          "Critical": "urgent"}[data["overall_severity"]]
    assert p["bands_status"] == "draft"
    assert p["factors"][0]["name"] == "Worst severity"
    assert sum(f["points"] for f in p["factors"]) == p["score"]


def test_no_priority_without_damage(client, engineer):
    _, headers = engineer
    from test_inspections import ROAD, photo_bytes, send
    for n in range(20):
        item = send(client, headers, ROAD, photo_bytes(500 + n * 4, 400)).get_json()["data"]
        if item["detection_status"] == "no_damage":
            assert item["priority"] is None
            return
    pytest.skip("mock found damage in every sample")
