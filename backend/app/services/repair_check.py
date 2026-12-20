"""Checks on a finished repair, made when the officer completes a task.

Three checks, each one passed, failed, unknown (could not be told) or not available:
1. Place: a repair photo was taken within REPAIR_RADIUS_M of the damage (needs the phone's GPS).
2. New photo: no repair photo is a copy of the photo of the damage.
3. Damage gone: the detector finds no damage in the repair photo. This needs the trained model.
   The test detector invents results, so it is never used for this check.

Outcome: "flagged" if any check failed; "verified" only if all three passed; otherwise
"needs_review", meaning the engineer must look at the photos. Nothing is closed or cancelled
automatically, and a check that could not be made never counts as a pass.
"""
from flask import current_app

from app.detection import DetectionError, get_provider
from app.extensions import db
from app.services import audit
from app.services.duplicates import distance_m
from app.services.images import file_on_disk
from app.utils.errors import ApiError
from app.utils.time import utcnow


def _check(key, label, status, detail):
    return {"key": key, "label": label, "status": status, "detail": detail}


def _repair_photos(task):
    return [i for i in task.images if i.kind == "post_repair"]


def check_place(task):
    label = "Photo taken at the damage"
    inspection = task.inspection
    radius = current_app.config["REPAIR_RADIUS_M"]
    located = [i for i in _repair_photos(task) if i.latitude is not None]
    if not located:
        return _check("place", label, "unknown",
                      "No repair photo has a location, so the place could not be confirmed.")
    nearest = min(
        distance_m(float(inspection.latitude), float(inspection.longitude),
                   float(i.latitude), float(i.longitude))
        for i in located
    )
    if nearest <= radius:
        return _check("place", label, "passed", f"{round(nearest)} m from the damage (limit {radius} m).")
    return _check("place", label, "failed",
                  f"{round(nearest)} m from the damage, more than the limit of {radius} m.")


def check_new_photo(task):
    label = "Not the original photo"
    originals = {i.sha256 for i in task.inspection.images if i.kind == "inspection"}
    photos = _repair_photos(task)
    if not photos:
        return _check("new_photo", label, "unknown", "There is no repair photo.")
    if any(i.sha256 in originals for i in photos):
        return _check("new_photo", label, "failed",
                      "A repair photo is the same file as the photo of the damage.")
    return _check("new_photo", label, "passed", "No repair photo is a copy of the original photo.")


def check_damage_gone(task):
    label = "Damage no longer detected"
    provider = get_provider()
    if provider.is_simulated:
        return _check("damage_gone", label, "not_available",
                      "Needs the trained model. The test detector cannot judge a repair.")
    found = 0
    try:
        for image in _repair_photos(task):
            found += len(provider.detect(str(file_on_disk(image)), task.inspection.category).detections)
    except DetectionError:
        return _check("damage_gone", label, "unknown", "The detector could not read the repair photo.")
    if found:
        return _check("damage_gone", label, "failed", f"{found} damage area(s) still detected in the repair photo.")
    return _check("damage_gone", label, "passed", "No damage detected in the repair photo.")


def outcome_of(checks):
    statuses = [c["status"] for c in checks]
    if "failed" in statuses:
        return "flagged"
    if all(s == "passed" for s in statuses):
        return "verified"
    return "needs_review"


def run(user, task):
    """Make the checks and store the result. The caller commits."""
    checks = [check_place(task), check_new_photo(task), check_damage_gone(task)]
    task.verification_outcome = outcome_of(checks)
    task.verification_json = {"checks": checks}
    task.verified_at = utcnow()
    audit.record(user, "repair_checked", "task", task.id, {"outcome": task.verification_outcome})
    return task.verification_outcome


def rerun(user, task):
    if task.status != "completed":
        raise ApiError(409, "not_completed", "Checks can be made once the repair is completed.")
    run(user, task)


def describe(task):
    if not task.verification_outcome:
        return None
    return {"outcome": task.verification_outcome, "checks": task.verification_json["checks"],
            "verified_at": task.verified_at}
