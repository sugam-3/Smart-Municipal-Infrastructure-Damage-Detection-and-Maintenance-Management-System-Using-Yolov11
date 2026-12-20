"""Runs the detector on an inspection's photo and saves what it finds."""
from flask import current_app

from app.detection import DetectionError, get_provider
from app.extensions import db
from app.models import Detection, DetectionRun
from app.services import audit, measurement, reports, severity
from app.services.images import file_on_disk
from app.utils.errors import ApiError
from app.utils.time import utcnow


def _photo(inspection):
    for image in inspection.images:
        if image.kind == "inspection":
            return image
    raise ApiError(409, "no_photo", "This inspection has no photo to analyse.")


def latest_run(inspection):
    return inspection.detection_runs[-1] if inspection.detection_runs else None


def run_detection(user, inspection):
    """Analyse the photo once. A failure is recorded and does not raise."""
    image = _photo(inspection)
    inspection.status = "processing"
    provider = get_provider()
    run = DetectionRun(
        inspection=inspection, image=image, provider=provider.name,
        model_name=provider.model_name, model_version=provider.model_version,
        is_simulated=provider.is_simulated, status="completed",
    )
    try:
        result = provider.detect(str(file_on_disk(image)), inspection.category)
        rows = []
        scale = measurement.mm_per_px(inspection)
        for found in result.detections:
            box = (found.x1, found.y1, found.x2, found.y2)
            level, _ = severity.evaluate(found.class_name, box, image.width, image.height, scale)
            rows.append(Detection(
                class_name=found.class_name, confidence=found.confidence,
                x1=found.x1, y1=found.y1, x2=found.x2, y2=found.y2,
                polygon_json=found.polygon,
                severity=level, system_severity=level, severity_source="rule",
            ))
    except Exception as error:
        message = str(error) if isinstance(error, DetectionError) else "Detection failed."
        if not isinstance(error, DetectionError):
            current_app.logger.exception("Detection crashed for inspection %s", inspection.id)
        run.status, run.error_message = "failed", message[:500]
        inspection.status = "failed"
        inspection.detection_status = "failed"
        inspection.overall_severity = None
    else:
        run.detections = rows
        inspection.status = "completed"
        inspection.detection_status = "damage_found" if rows else "no_damage"
        inspection.overall_severity = severity.highest(r.severity for r in rows)
    run.finished_at = utcnow()
    db.session.add(run)
    db.session.flush()
    if run.status == "completed":
        reports.create_snapshot(user, inspection)
    audit.record(user, "detection_run", "inspection", inspection.id,
                 {"provider": provider.name, "result": run.status})
    db.session.commit()
    return run


def contract(inspection):
    """The one response format the app relies on, whatever provider produced it."""
    run = latest_run(inspection)
    if run is None:
        raise ApiError(404, "no_detection", "Detection has not run for this inspection.")
    scale = measurement.mm_per_px(inspection)
    return {
        "status": run.status,
        "error": run.error_message,
        "provider": run.provider,
        "is_simulated": run.is_simulated,
        "model": {"name": run.model_name, "version": run.model_version},
        "image": {"id": run.image.id, "width": run.image.width, "height": run.image.height},
        "detections": [
            {
                "id": d.id, "class_name": d.class_name, "confidence": float(d.confidence),
                "bbox": {"x1": d.x1, "y1": d.y1, "x2": d.x2, "y2": d.y2},
                "size_mm": measurement.box_size_mm(scale, d.x1, d.y1, d.x2, d.y2),
                "polygon": d.polygon_json,
                "area_mm2": measurement.polygon_area_mm2(scale, d.polygon_json),
                "severity": d.severity, "system_severity": d.system_severity,
                "severity_source": d.severity_source,
            }
            for d in run.detections
        ],
    }
