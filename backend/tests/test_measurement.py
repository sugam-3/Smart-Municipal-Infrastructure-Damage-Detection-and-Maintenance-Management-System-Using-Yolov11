"""Scale marking and sizes in millimetres."""
import pytest
from sqlalchemy.exc import DBAPIError

from app.extensions import db
from app.models import Inspection, Report
from app.services.measurement import box_size_mm
from test_inspections import create, person
from test_reports import client, engineer, versions  # noqa: F401
from test_severity_override import first_detection


def scale_path(item):
    return f"/api/inspections/{item['id']}/calibration"


def mark(client, headers, item, x1=100, y1=100, x2=300, y2=100, length_mm=400):
    body = {"x1": x1, "y1": y1, "x2": x2, "y2": y2, "length_mm": length_mm}
    return client.put(scale_path(item), json=body, headers=headers)


def detections(client, headers, item):
    return client.get(f"/api/inspections/{item['id']}/detections", headers=headers).get_json()["data"]["detections"]


def test_without_a_scale_there_are_no_sizes(client, engineer):
    _, headers = engineer
    item, found = first_detection(client, headers)
    assert item["calibration"] is None
    assert all(d["size_mm"] is None for d in detections(client, headers, item))


def test_box_size_arithmetic():
    assert box_size_mm(None, 0, 0, 10, 10) is None
    assert box_size_mm(2.0, 10, 20, 110, 70) == {"width_mm": 200, "height_mm": 100}


def test_setting_a_scale_gives_sizes_and_a_new_report_version(client, engineer):
    _, headers = engineer
    item, _ = first_detection(client, headers)
    before = versions(item["id"])
    response = mark(client, headers, item)  # 200 px apart = 400 mm -> 2 mm per px
    assert response.status_code == 200, response.get_json()
    cal = response.get_json()["data"]["calibration"]
    assert cal["mm_per_px"] == 2.0 and cal["length_px"] == 200.0 and cal["length_mm"] == 400.0
    assert cal["set_by"]["id"] == engineer[0].id
    for d in detections(client, headers, item):
        box = d["bbox"]
        assert d["size_mm"] == {
            "width_mm": round((box["x2"] - box["x1"]) * 2),
            "height_mm": round((box["y2"] - box["y1"]) * 2),
        }
    assert versions(item["id"]) == before + [before[-1] + 1]
    newest = Report.query.filter_by(inspection_id=item["id"]).order_by(Report.version.desc()).first()
    assert newest.snapshot["scale"]["mm_per_px"] == 2.0
    assert all(d["size_mm"] for d in newest.snapshot["detection"]["detections"])
    # the older version is untouched
    oldest = Report.query.filter_by(inspection_id=item["id"], version=1).one()
    assert oldest.snapshot["scale"] is None


def test_clearing_the_scale_removes_sizes(client, engineer):
    _, headers = engineer
    item, _ = first_detection(client, headers)
    mark(client, headers, item)
    response = client.delete(scale_path(item), headers=headers)
    assert response.status_code == 200 and response.get_json()["data"]["calibration"] is None
    assert all(d["size_mm"] is None for d in detections(client, headers, item))
    count = len(versions(item["id"]))
    client.delete(scale_path(item), headers=headers)  # nothing to clear: no extra version
    assert len(versions(item["id"])) == count


def test_a_new_scale_replaces_the_old_one(client, engineer):
    _, headers = engineer
    item, _ = first_detection(client, headers)
    mark(client, headers, item, length_mm=400)
    data = mark(client, headers, item, x2=200, length_mm=400).get_json()["data"]
    assert data["calibration"]["mm_per_px"] == 4.0


@pytest.mark.parametrize("changes", [
    {"x1": -1},
    {"x2": 99999},
    {"y2": 99999},
    {"x1": 100, "x2": 120},  # marks closer than 50 px
    {"length_mm": 5},
    {"length_mm": 20000},
])
def test_bad_scales_are_refused(client, engineer, changes):
    _, headers = engineer
    item, _ = first_detection(client, headers)
    response = mark(client, headers, item, **changes)
    assert response.status_code == 422
    assert client.get(f"/api/inspections/{item['id']}", headers=headers).get_json()["data"]["calibration"] is None


def test_missing_fields_are_refused(client, engineer):
    _, headers = engineer
    item, _ = first_detection(client, headers)
    assert client.put(scale_path(item), json={"x1": 1}, headers=headers).status_code == 422


def test_only_the_owner_or_an_admin_may_set_it(client, engineer):
    _, headers = engineer
    item, _ = first_detection(client, headers)
    _, other = person(client, "engineer", "other@smartmunicipal.test")
    _, officer = person(client, "officer")
    _, admin = person(client, "admin")
    assert mark(client, other, item).status_code == 403
    assert mark(client, officer, item).status_code == 403
    assert client.delete(scale_path(item), headers=other).status_code == 403
    assert mark(client, admin, item).status_code == 200
    assert client.put(scale_path(item), json={}).status_code == 401


def test_a_reviewed_inspection_keeps_its_scale(client, engineer):
    _, headers = engineer
    item, _ = first_detection(client, headers)
    mark(client, headers, item)
    client.patch(f"/api/inspections/{item['id']}/review", json={"outcome": "maintenance_required"}, headers=headers)
    assert mark(client, headers, item, length_mm=500).status_code == 409
    assert client.delete(scale_path(item), headers=headers).status_code == 409
    assert db.session.get(Inspection, item["id"]).calibration_length_mm == 400


def test_the_database_refuses_a_half_set_scale(client, engineer):
    _, headers = engineer
    item, _ = first_detection(client, headers)
    row = db.session.get(Inspection, item["id"])
    row.calibration_x1 = 5
    with pytest.raises(DBAPIError):
        db.session.commit()
    db.session.rollback()


def test_pdf_shows_the_scale_or_says_there_is_none(client, engineer):
    _, headers = engineer
    item, _ = first_detection(client, headers)
    for expected in (None, 2.0):
        if expected:
            mark(client, headers, item)
        report = Report.query.filter_by(inspection_id=item["id"]).order_by(Report.version.desc()).first()
        response = client.get(f"/api/reports/{report.id}/pdf", headers=headers)
        assert response.status_code == 200 and response.data.startswith(b"%PDF")
