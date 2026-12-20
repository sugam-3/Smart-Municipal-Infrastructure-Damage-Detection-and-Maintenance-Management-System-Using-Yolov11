"""The summary draft: template by default, optional Gemini, guards, saving and reports.
Gemini is never called: the request function is replaced with canned answers."""
import pytest

from app.models import Report
from app.services import summary
from app.services.summary import DraftError, template_draft
from test_inspections import person
from test_reports import client, engineer, versions  # noqa: F401
from test_severity_override import first_detection


def draft(client, headers, item):
    return client.post(f"/api/inspections/{item['id']}/summary/draft", headers=headers)


def save(client, headers, item, text="Pothole near the junction, needs repair soon.", source="written"):
    return client.put(f"/api/inspections/{item['id']}/summary", json={"text": text, "source": source},
                      headers=headers)


@pytest.fixture
def llm(app):
    app.config.update(LLM_DRAFT_ENABLED=True, GEMINI_API_KEY="test-key", GEMINI_MODEL="test-model")
    yield
    app.config.update(LLM_DRAFT_ENABLED=False)


def answer(text):
    return {"candidates": [{"content": {"parts": [{"text": text}]}}]}


def test_template_works_without_gemini(client, engineer):
    _, headers = engineer
    item, _ = first_detection(client, headers)
    assert item["llm_available"] is False
    r = draft(client, headers, item)
    assert r.status_code == 200
    body = r.get_json()["data"]
    assert body["source"] == "template" and body["note"] is None
    assert "Overall severity is" in body["text"]
    assert "simulated" in body["text"]


def test_facts_exclude_private_details(client, engineer):
    _, headers = engineer
    item, _ = first_detection(client, headers)
    from app.extensions import db
    from app.models import Inspection
    f = summary.facts(db.session.get(Inspection, item["id"]))
    blob = str(f)
    for forbidden in ("latitude", "longitude", "address", "description", "engineer", "email"):
        assert forbidden not in blob


def test_gemini_draft_used_when_on(client, engineer, llm, monkeypatch):
    _, headers = engineer
    item, _ = first_detection(client, headers)
    sent = []
    def fake(prompt):
        sent.append(prompt)
        return answer("A short summary with no numbers at all.")
    monkeypatch.setattr(summary, "_request", fake)
    body = draft(client, headers, item).get_json()["data"]
    assert body["source"] == "gemini" and body["text"].startswith("A short summary")
    assert "FACTS" in sent[0] and "test-key" not in sent[0]


def test_invented_numbers_fall_back_to_template(client, engineer, llm, monkeypatch):
    _, headers = engineer
    item, _ = first_detection(client, headers)
    monkeypatch.setattr(summary, "_request", lambda p: answer("Repair will cost NPR 987654 within 31337 days."))
    body = draft(client, headers, item).get_json()["data"]
    assert body["source"] == "template"
    assert "numbers that are not" in body["note"]


@pytest.mark.parametrize("bad", [{}, {"candidates": []}, answer("")])
def test_bad_or_failed_gemini_falls_back(client, engineer, llm, monkeypatch, bad):
    _, headers = engineer
    item, _ = first_detection(client, headers)
    monkeypatch.setattr(summary, "_request", lambda p: bad)
    body = draft(client, headers, item).get_json()["data"]
    assert body["source"] == "template" and "template draft is shown" in body["note"]


def test_network_failure_falls_back(client, engineer, llm, monkeypatch):
    _, headers = engineer
    item, _ = first_detection(client, headers)
    def boom(p):
        raise DraftError("Gemini could not be reached.")
    monkeypatch.setattr(summary, "_request", boom)
    r = draft(client, headers, item)
    assert r.status_code == 200 and r.get_json()["data"]["source"] == "template"


def test_numbers_in_template_text_are_in_facts():
    f = {"infrastructure": "road", "ward": 5, "detections_found": 1,
         "detections": [{"damage": "Pothole", "severity": "High", "size_mm": "300 x 200"}],
         "overall_severity": "High", "priority_level": "high", "priority_score": 62,
         "road_type_nearby": "primary", "places_nearby": ["school 45 m"], "detection_is_simulated": False}
    assert "300 x 200 mm" in template_draft(f)


def test_save_validates_and_keeps_a_report_version(client, engineer):
    _, headers = engineer
    item, _ = first_detection(client, headers)
    assert save(client, headers, item, text="short").status_code == 422
    assert save(client, headers, item, source="robot").status_code == 422
    count = len(versions(item["id"]))
    r = save(client, headers, item, source="gemini")
    assert r.status_code == 200
    saved = r.get_json()["data"]["summary"]
    assert saved["ai_assisted"] is True and saved["by"]["id"] == engineer[0].id
    assert len(versions(item["id"])) == count + 1
    snap = Report.query.filter_by(inspection_id=item["id"]).order_by(Report.version.desc()).first().snapshot
    assert snap["summary"]["text"].startswith("Pothole near") and snap["summary"]["ai_assisted"] is True
    # Editing it again records that it is no longer a pure draft source.
    again = save(client, headers, item, text="Rewritten by the engineer entirely.", source="written")
    assert again.get_json()["data"]["summary"]["ai_assisted"] is False


def test_pdf_contains_summary_label(client, engineer):
    _, headers = engineer
    item, _ = first_detection(client, headers)
    save(client, headers, item, source="gemini")
    report = Report.query.filter_by(inspection_id=item["id"]).order_by(Report.version.desc()).first()
    r = client.get(f"/api/reports/{report.id}/pdf", headers=headers)
    assert r.status_code == 200 and r.data[:4] == b"%PDF"


def test_only_owner_or_admin_and_not_after_review(client, engineer):
    _, headers = engineer
    item, _ = first_detection(client, headers)
    _, other = person(client, "engineer", email="second.engineer@example.com")
    assert draft(client, other, item).status_code == 403
    assert save(client, other, item).status_code == 403
    _, officer = person(client, "officer")
    assert draft(client, officer, item).status_code == 403
    r = client.patch(f"/api/inspections/{item['id']}/review",
                     json={"outcome": "maintenance_required"}, headers=headers)
    assert r.status_code == 200
    assert save(client, headers, item).status_code == 409
    assert draft(client, headers, item).status_code == 409


@pytest.mark.parametrize("error,expected", [
    ("http404", "GEMINI_MODEL"), ("http403", "GEMINI_API_KEY"), ("http429", "limit"),
    ("cert", "certificate"), ("timeout", "in time"), ("refused", "Could not connect"),
])
def test_failure_notes_name_the_cause(client, engineer, llm, monkeypatch, error, expected):
    import ssl
    import urllib.error
    import urllib.request
    _, headers = engineer
    item, _ = first_detection(client, headers)

    def fail(*args, **kwargs):
        if error.startswith("http"):
            raise urllib.error.HTTPError("u", int(error[4:]), "x", {}, None)
        if error == "cert":
            raise urllib.error.URLError(ssl.SSLCertVerificationError("CERTIFICATE_VERIFY_FAILED"))
        if error == "timeout":
            raise TimeoutError("timed out")
        raise urllib.error.URLError(ConnectionRefusedError("refused"))
    monkeypatch.setattr(urllib.request, "urlopen", fail)
    body = draft(client, headers, item).get_json()["data"]
    assert body["source"] == "template" and expected in body["note"]
    assert "test-key" not in body["note"]
