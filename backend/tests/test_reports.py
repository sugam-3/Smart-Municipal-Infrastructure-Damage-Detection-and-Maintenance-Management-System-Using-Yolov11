import pytest

from app.extensions import db
from app.models import Inspection, MaintenanceTask, Report
from test_inspections import ROAD, create, person, photo_bytes, send
from test_severity_override import first_detection


@pytest.fixture
def client(app):
    return app.test_client()


@pytest.fixture
def engineer(client):
    return person(client, "engineer")


def versions(inspection_id):
    return [r.version for r in Report.query.filter_by(inspection_id=inspection_id).order_by(Report.version)]


def test_report_saved_when_detection_completes(client, engineer):
    item = create(client, engineer[1])
    assert versions(item["id"]) == [1]
    report = Report.query.one()
    assert report.reference_code == item["reference_code"].replace("INS-", "RPT-")
    assert report.snapshot["review"] is None and report.snapshot["category"] == "road"
    assert report.snapshot["detection"]["is_simulated"] is True


def test_failed_detection_makes_no_report_until_retry(app, client, engineer):
    app.config["MOCK_DETECTION_MODE"] = "failed"
    item = create(client, engineer[1])
    assert versions(item["id"]) == []
    app.config["MOCK_DETECTION_MODE"] = "normal"
    client.post(f"/api/inspections/{item['id']}/detect", headers=engineer[1])
    assert versions(item["id"]) == [1]


def test_review_adds_a_version_and_old_one_stays_unchanged(client, engineer):
    _, headers = engineer
    item, found = first_detection(client, headers)
    level = "Critical" if found.severity != "Critical" else "Low"
    client.patch(f"/api/detections/{found.id}/severity",
                 json={"severity": level, "reason": "Field check"}, headers=headers)
    client.patch(f"/api/inspections/{item['id']}/review",
                 json={"outcome": "maintenance_required", "remarks": "Fix soon"}, headers=headers)
    assert versions(item["id"]) == [1, 2]
    first, second = Report.query.order_by(Report.version).filter_by(inspection_id=item["id"]).all()
    assert first.snapshot["detection"]["detections"][0]["severity_source"] == "rule"
    assert first.snapshot["review"] is None
    changed = second.snapshot["detection"]["detections"][0]
    assert changed["severity"] == level and changed["changes"][0]["reason"] == "Field check"
    assert second.snapshot["review"]["remarks"] == "Fix soon"

    listed = client.get("/api/reports", headers=headers).get_json()
    mine = [r for r in listed["data"] if r["inspection_id"] == item["id"]]
    assert [r["version"] for r in mine] == [2]  # only the newest per inspection
    history = client.get(f"/api/reports?inspection_id={item['id']}", headers=headers).get_json()
    assert [r["version"] for r in history["data"]] == [2, 1]
    assert "snapshot" not in history["data"][0]
    assert history["data"][0]["inspection_code"] == item["reference_code"]
    detail = client.get(f"/api/reports/{second.id}", headers=headers).get_json()["data"]
    assert detail["snapshot"]["review"]["outcome"] == "maintenance_required"


def test_pdf(client, engineer):
    _, headers = engineer
    item, found = first_detection(client, headers)
    report = Report.query.filter_by(inspection_id=item["id"]).one()
    response = client.get(f"/api/reports/{report.id}/pdf", headers=headers)
    assert response.status_code == 200 and response.mimetype == "application/pdf"
    assert response.data.startswith(b"%PDF") and len(response.data) > 5000
    assert f"{report.reference_code}-v1.pdf" in response.headers["Content-Disposition"]
    assert client.get(f"/api/reports/{report.id}/pdf").status_code == 401


def test_pdf_handles_no_damage_and_markup_in_text(app, client, engineer):
    app.config["MOCK_DETECTION_MODE"] = "no_damage"
    item = create(client, engineer[1], address="<b>Ward & <i>Road</i>")
    report = Report.query.filter_by(inspection_id=item["id"]).one()
    response = client.get(f"/api/reports/{report.id}/pdf", headers=engineer[1])
    assert response.status_code == 200 and response.data.startswith(b"%PDF")


def test_officer_sees_reports_only_for_own_task(client, engineer):
    item = create(client, engineer[1])
    report = Report.query.one()
    officer, headers = person(client, "officer")
    assert client.get("/api/reports", headers=headers).get_json()["data"] == []
    assert client.get(f"/api/reports/{report.id}", headers=headers).status_code == 403
    assert client.get(f"/api/reports/{report.id}/pdf", headers=headers).status_code == 403
    db.session.add(MaintenanceTask(
        reference_code="MT-T-1", inspection_id=item["id"], created_by=engineer[0].id,
        assigned_to=officer.id, status="assigned",
    ))
    db.session.commit()
    assert len(client.get("/api/reports", headers=headers).get_json()["data"]) == 1
    assert client.get(f"/api/reports/{report.id}/pdf", headers=headers).status_code == 200


def test_deleted_inspection_hides_reports(client, engineer):
    item = create(client, engineer[1])
    report = Report.query.one()
    client.delete(f"/api/inspections/{item['id']}", headers=engineer[1])
    assert client.get(f"/api/reports/{report.id}", headers=engineer[1]).status_code == 404
    assert client.get("/api/reports", headers=engineer[1]).get_json()["data"] == []
    assert client.get("/api/reports/999", headers=engineer[1]).status_code == 404
