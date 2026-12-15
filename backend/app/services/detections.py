"""Engineer changes to a detection's severity, kept with who and why."""
from app import constants as c
from app.extensions import db
from app.models import Detection, SeverityChange
from app.services import audit, severity
from app.services.detection import latest_run
from app.utils.errors import ApiError


def _find(detection_id, lock=False):
    detection = db.session.get(Detection, detection_id)
    inspection = detection.run.inspection if detection else None
    if inspection is None or inspection.deleted_at is not None:
        raise ApiError(404, "detection_not_found", "That detection does not exist.")
    if lock:  # serialise changes to the same inspection
        db.session.get(type(inspection), inspection.id, with_for_update=True)
        db.session.refresh(detection)
    return detection, inspection


def get_detection(user, detection_id):
    detection, inspection = _find(detection_id)
    if user.role == "officer" and not any(
        t.assigned_to == user.id for t in inspection.tasks
    ):
        raise ApiError(403, "forbidden", "You can only open detections for your own tasks.")
    return detection


def change_severity(user, detection_id, new_severity, reason):
    detection, inspection = _find(detection_id, lock=True)
    if inspection.status == "reviewed":
        raise ApiError(409, "already_reviewed", "A reviewed inspection cannot be changed.")
    if detection.run is not latest_run(inspection):
        raise ApiError(409, "outdated_detection", "This detection belongs to an older run.")
    if new_severity == detection.severity:
        raise ApiError(422, "validation_failed", "Check the highlighted fields.",
                       {"severity": ["This is already the current severity."]})

    db.session.add(SeverityChange(
        detection=detection, old_severity=detection.severity,
        new_severity=new_severity, changed_by=user.id, reason=reason,
    ))
    detection.severity = new_severity
    detection.severity_source = "engineer"
    inspection.overall_severity = severity.highest(
        d.severity for d in detection.run.detections
    )
    audit.record(user, "severity_changed", "detection", detection.id,
                 {"from": detection.system_severity, "to": new_severity})
    db.session.commit()
    return detection
