from app.models import Image, Inspection, Report, User
from app.services.report_pdf import MARKER, printable, text


def test_nepali_text_is_replaced_not_drawn_wrongly():
    assert printable("Ward 5, काठमाडौं road") == f"Ward 5, {MARKER} road"
    assert printable("Café <ok> – 50 µm") == "Café <ok> – 50 µm"  # Latin and punctuation are kept
    assert text("खाल्डो") == MARKER
    assert text(None) == "-"
    assert text("a & b") == "a &amp; b"


def test_seed_creates_reports_and_reset_demo_starts_clean(app, monkeypatch):
    monkeypatch.setenv("SEED_PASSWORD", "demo-password-1")
    runner = app.test_cli_runner()

    refused = runner.invoke(args=["reset-demo"])
    assert refused.exit_code != 0 and "--yes" in refused.output

    first = runner.invoke(args=["reset-demo", "--yes"])
    assert first.exit_code == 0, first.output
    assert User.query.count() == 5
    inspections = Inspection.query.count()
    assert inspections == 6
    # every inspection whose detection finished has a report
    assert Report.query.count() == inspections

    # changes made during a demo are wiped by the next reset
    Inspection.query.first().description = "changed in the demo"
    from app.extensions import db
    db.session.commit()
    second = runner.invoke(args=["reset-demo", "--yes"])
    assert second.exit_code == 0, second.output
    assert Inspection.query.filter_by(description="changed in the demo").count() == 0
    assert Image.query.count() > 0


from tests.test_reports import client, create, engineer  # noqa: E402,F401


def test_pdf_with_nepali_text_still_builds(client, engineer):
    item = create(client, engineer[1], address="वार्ड ५, बानेश्वर")
    report = Report.query.filter_by(inspection_id=item["id"]).one()
    response = client.get(f"/api/reports/{report.id}/pdf", headers=engineer[1])
    assert response.status_code == 200 and response.data.startswith(b"%PDF")
    # the report data itself keeps the real Nepali text
    detail = client.get(f"/api/reports/{report.id}", headers=engineer[1]).get_json()["data"]
    assert detail["snapshot"]["location"]["address"] == "वार्ड ५, बानेश्वर"
