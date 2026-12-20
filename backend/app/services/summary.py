"""The inspection summary: a draft the engineer edits and saves.

A plain template always works. When switched on (LLM_DRAFT_ENABLED with a key and model in
backend/.env), Gemini may word the draft instead. Rules that keep this honest:
- Only system facts are sent (damage type, size, severity, priority, ward, nearby roads and
  places). Never the photo, coordinates, address, free-text description or any person's name.
- A draft is never saved by itself. The engineer reads, edits and saves it.
- A Gemini draft that contains a number not found in the facts is thrown away and the template
  is shown instead, with a note.
- A saved summary says whether the draft came from Gemini.
"""
import json
import re
import urllib.error
import urllib.request

from flask import current_app

from app.extensions import db
from app.services import audit, measurement, reports, rules
from app.utils.errors import ApiError
from app.utils.time import utcnow

MIN_CHARS, MAX_CHARS = 10, 2000
SOURCES = ("template", "gemini", "written")


class DraftError(Exception):
    pass


HTTP_REASONS = {
    400: "Gemini rejected the request. Check GEMINI_API_KEY and GEMINI_MODEL in backend/.env.",
    401: "Gemini did not accept the key. Check GEMINI_API_KEY in backend/.env.",
    403: "Gemini refused this key. Check GEMINI_API_KEY and that the API is enabled for it.",
    404: "Gemini does not know this model. Check GEMINI_MODEL in backend/.env.",
    429: "Gemini says the free limit was reached. Wait a while and try again.",
}


def facts(inspection):
    """Everything the draft may mention. This is also exactly what Gemini is given."""
    run = inspection.detection_runs[-1]
    scale = measurement.mm_per_px(inspection)
    items = []
    for d in run.detections:
        size = measurement.box_size_mm(scale, d.x1, d.y1, d.x2, d.y2)
        items.append({
            "damage": d.class_name, "severity": d.severity,
            "size_mm": f"{size['width_mm']} x {size['height_mm']}" if size else None,
        })
    priority = rules.priority(inspection)
    context = inspection.context_json or {}
    road = context.get("road")
    return {
        "infrastructure": inspection.category,
        "ward": inspection.ward_no,
        "detections_found": len(items),
        "detections": items,
        "overall_severity": inspection.overall_severity,
        "priority_level": priority["level"] if priority else None,
        "priority_score": priority["score"] if priority else None,
        "road_type_nearby": road["class"] if road else None,
        "places_nearby": [f"{p['kind']} {p['distance_m']} m" for p in context.get("places", [])],
        "detection_is_simulated": run.is_simulated,
    }


def template_draft(f):
    where = f"ward {f['ward']}" if f["ward"] else "the inspected location"
    if not f["detections"]:
        return (f"Inspection of {f['infrastructure']} infrastructure at {where}. "
                "No damage was detected on the photo.")
    parts = []
    for d in f["detections"]:
        size = f", about {d['size_mm']} mm" if d["size_mm"] else ""
        parts.append(f"{d['damage']} ({d['severity']} severity{size})")
    text = (f"Inspection of {f['infrastructure']} infrastructure at {where} found "
            f"{f['detections_found']} damage area(s): " + "; ".join(parts) + ". "
            f"Overall severity is {f['overall_severity']}.")
    if f["priority_level"]:
        text += f" Repair priority is {f['priority_level']} (score {f['priority_score']} of 100)."
    if f["road_type_nearby"]:
        text += f" The damage is on or beside a {f['road_type_nearby']} road."
    if f["places_nearby"]:
        text += " Nearby: " + ", ".join(f["places_nearby"]) + "."
    if f["detection_is_simulated"]:
        text += " The detection is simulated test data."
    return text


PROMPT = (
    "You write short inspection summaries for a municipal maintenance record in Nepal.\n"
    "Write 3 to 5 plain sentences using ONLY the JSON facts below. Use every number and unit "
    "exactly as given; do not convert, round or add numbers. Do not invent causes, costs, "
    "repair methods, dates or names. If a value is null, leave it out. Output the summary "
    "text only, with no heading or markdown.\n\nFACTS:\n"
)


def _request(prompt):
    """One call to Gemini. Tests replace this function; they never reach the network."""
    config = current_app.config
    url = f"{config['GEMINI_URL']}/{config['GEMINI_MODEL']}:generateContent"
    body = json.dumps({"contents": [{"parts": [{"text": prompt}]}]}).encode()
    request = urllib.request.Request(url, data=body, headers={
        "Content-Type": "application/json", "x-goog-api-key": config["GEMINI_API_KEY"]})
    try:
        with urllib.request.urlopen(request, timeout=config["GEMINI_TIMEOUT_S"]) as r:
            return json.loads(r.read().decode())
    except urllib.error.HTTPError as error:
        reason = HTTP_REASONS.get(error.code, f"Gemini answered with an error (HTTP {error.code})")
        current_app.logger.warning("Gemini request failed: HTTP %s", error.code)
        raise DraftError(reason) from error
    except (urllib.error.URLError, TimeoutError, OSError, ValueError) as error:
        # Log the kind of failure only; the key is in a header and never in the message.
        inner = getattr(error, "reason", error)
        current_app.logger.warning("Gemini request failed: %s (%s)", type(error).__name__, type(inner).__name__)
        text = str(inner).lower()
        if "certificate" in text or "ssl" in text:
            raise DraftError("The secure connection to Gemini failed (certificate problem on this computer).") from error
        if isinstance(inner, TimeoutError) or "timed out" in text:
            raise DraftError("Gemini did not answer in time.") from error
        raise DraftError("Could not connect to Gemini (no internet, or the address is blocked).") from error


def _numbers(text):
    return set(re.findall(r"\d+(?:\.\d+)?", text))


def gemini_draft(f):
    payload = json.dumps(f, indent=1)
    try:
        answer = _request(PROMPT + payload)
        text = answer["candidates"][0]["content"]["parts"][0]["text"].strip()
    except DraftError:
        raise
    except (KeyError, IndexError, TypeError, AttributeError) as error:
        raise DraftError("Gemini gave an unexpected answer.") from error
    if not text or len(text) > MAX_CHARS:
        raise DraftError("Gemini gave an unusable answer.")
    stray = _numbers(text) - _numbers(payload)
    if stray:
        raise DraftError("Gemini added numbers that are not in the inspection facts.")
    return text


def draft(user, inspection):
    """A draft and where it came from. Falls back to the template; never raises for Gemini."""
    measurement._check_editable(user, inspection)
    runs = inspection.detection_runs
    if not runs or runs[-1].status != "completed":
        raise ApiError(409, "no_result", "Run detection successfully before writing a summary.")
    f = facts(inspection)
    note = None
    if current_app.config["LLM_DRAFT_ENABLED"]:
        try:
            text = gemini_draft(f)
            audit.record(user, "summary_drafted", "inspection", inspection.id, {"source": "gemini"})
            db.session.commit()
            return {"text": text, "source": "gemini", "note": None}
        except DraftError as error:
            note = f"{error} A template draft is shown instead."
    return {"text": template_draft(f), "source": "template", "note": note}


def save(user, inspection, text, source):
    measurement._check_editable(user, inspection)
    text = (text or "").strip()
    problems = {}
    if not MIN_CHARS <= len(text) <= MAX_CHARS:
        problems["text"] = f"Write {MIN_CHARS} to {MAX_CHARS} characters."
    if source not in SOURCES:
        problems["source"] = "Unknown source."
    if problems:
        raise ApiError(422, "validation_failed", "Check the summary.", problems)
    inspection.summary_text = text
    inspection.summary_ai_assisted = source == "gemini"
    inspection.summary_by = user.id
    inspection.summary_at = utcnow()
    audit.record(user, "summary_saved", "inspection", inspection.id, {"source": source})
    db.session.flush()
    runs = inspection.detection_runs
    if runs and runs[-1].status == "completed":
        reports.create_snapshot(user, inspection)


def describe(inspection):
    if not inspection.summary_text:
        return None
    return {"text": inspection.summary_text, "ai_assisted": inspection.summary_ai_assisted,
            "by": inspection.summarised_by, "at": inspection.summary_at}
