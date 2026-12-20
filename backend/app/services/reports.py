"""Reports are saved snapshots. Later changes to an inspection never alter an old report."""
from datetime import timezone

from sqlalchemy import and_, func, select
from sqlalchemy.orm import selectinload

from app.extensions import db
from app.services import measurement, rules, surroundings
from app.models import Inspection, MaintenanceTask, Report
from app.utils.errors import ApiError
from app.utils.pagination import paginate
from app.utils.time import utcnow


def _iso(value):
    if value is None:
        return None
    return value.replace(tzinfo=timezone.utc).isoformat()


def _person(user):
    return {"id": user.id, "full_name": user.full_name} if user else None


def _scale_snapshot(inspection):
    scale = measurement.describe(inspection)
    if scale is None:
        return None
    return {
        "length_mm": scale["length_mm"],
        "length_px": scale["length_px"],
        "mm_per_px": scale["mm_per_px"],
        "set_by": _person(scale["set_by"]),
        "set_at": _iso(scale["set_at"]),
    }


def _context_snapshot(inspection):
    context = surroundings.describe(inspection)
    if context is None:
        return None
    return {**context, "fetched_at": _iso(context["fetched_at"])}


def _summary_snapshot(inspection):
    if not inspection.summary_text:
        return None
    return {"text": inspection.summary_text, "ai_assisted": inspection.summary_ai_assisted,
            "by": _person(inspection.summarised_by), "at": _iso(inspection.summary_at)}


def build_snapshot(inspection):
    runs = inspection.detection_runs
    run = runs[-1] if runs else None
    scale = measurement.mm_per_px(inspection)
    detection = None
    if run:
        detection = {
            "status": run.status,
            "error": run.error_message,
            "provider": run.provider,
            "is_simulated": run.is_simulated,
            "model": {"name": run.model_name, "version": run.model_version},
            "image": {"id": run.image.id, "width": run.image.width, "height": run.image.height},
            "detections": [
                {
                    "id": d.id,
                    "class_name": d.class_name,
                    "confidence": float(d.confidence),
                    "bbox": {"x1": d.x1, "y1": d.y1, "x2": d.x2, "y2": d.y2},
                    "size_mm": measurement.box_size_mm(scale, d.x1, d.y1, d.x2, d.y2),
                    "area_mm2": measurement.polygon_area_mm2(scale, d.polygon_json),
                    "severity": d.severity,
                    "system_severity": d.system_severity,
                    "severity_source": d.severity_source,
                    "changes": [
                        {
                            "old_severity": ch.old_severity,
                            "new_severity": ch.new_severity,
                            "reason": ch.reason,
                            "by": _person(ch.user),
                            "at": _iso(ch.created_at),
                        }
                        for ch in d.severity_changes
                    ],
                }
                for d in run.detections
            ],
        }
    review = None
    if inspection.status == "reviewed":
        review = {
            "outcome": inspection.review_outcome,
            "remarks": inspection.review_remarks,
            "reviewer": _person(inspection.reviewer),
            "reviewed_at": _iso(inspection.reviewed_at),
        }
    return {
        "inspection_code": inspection.reference_code,
        "category": inspection.category,
        "description": inspection.description,
        "location": {
            "latitude": float(inspection.latitude),
            "longitude": float(inspection.longitude),
            "source": inspection.location_source,
            "accuracy_m": float(inspection.gps_accuracy_m) if inspection.gps_accuracy_m is not None else None,
            "ward_no": inspection.ward_no,
            "address": inspection.address,
        },
        "captured_at": _iso(inspection.captured_at),
        "engineer": _person(inspection.engineer),
        "status": inspection.status,
        "overall_severity": inspection.overall_severity,
        "scale": _scale_snapshot(inspection),
        "priority": rules.priority(inspection),
        "context": _context_snapshot(inspection),
        "summary": _summary_snapshot(inspection),
        "detection": detection,
        "review": review,
        "generated_at": _iso(utcnow()),
    }


def create_snapshot(user, inspection):
    """Add the next version. The caller commits it with the change that caused it."""
    last = db.session.scalar(
        select(func.max(Report.version)).where(Report.inspection_id == inspection.id)
    )
    report = Report(
        reference_code=inspection.reference_code.replace("INS-", "RPT-", 1),
        inspection_id=inspection.id,
        version=(last or 0) + 1,
        snapshot=build_snapshot(inspection),
        generated_by=user.id,
    )
    db.session.add(report)
    return report


def _forbidden():
    return ApiError(403, "forbidden", "You can only open reports for your own tasks.")


def get_report(user, report_id):
    report = db.session.get(Report, report_id)
    inspection = report.inspection if report else None
    if inspection is None or inspection.deleted_at is not None:
        raise ApiError(404, "report_not_found", "That report does not exist.")
    if user.role == "officer" and not any(t.assigned_to == user.id for t in inspection.tasks):
        raise _forbidden()
    return report


def list_reports(user, page, per_page, inspection_id=None):
    """Newest version of each inspection's report, or every version of one inspection."""
    query = (
        select(Report)
        .join(Inspection, Inspection.id == Report.inspection_id)
        .where(Inspection.deleted_at.is_(None))
        .options(selectinload(Report.generator))
    )
    if inspection_id:
        query = query.where(Report.inspection_id == inspection_id)
    else:
        newest = (
            select(Report.inspection_id, func.max(Report.version).label("v"))
            .group_by(Report.inspection_id)
            .subquery()
        )
        query = query.join(
            newest, and_(Report.inspection_id == newest.c.inspection_id,
                         Report.version == newest.c.v)
        )
    if user.role == "officer":
        query = query.where(
            Report.inspection_id.in_(
                select(MaintenanceTask.inspection_id).where(MaintenanceTask.assigned_to == user.id)
            )
        )
    query = query.order_by(Report.id.desc())
    return paginate(query, page, per_page)


def backfill(user):
    """Give every inspection that has no report its first one. Returns how many."""
    ids = db.session.scalars(
        select(Inspection.id).where(
            Inspection.deleted_at.is_(None),
            Inspection.detection_status != "pending",
            Inspection.detection_status != "failed",
            ~Inspection.id.in_(select(Report.inspection_id)),
        )
    ).all()
    for inspection_id in ids:
        create_snapshot(user, db.session.get(Inspection, inspection_id))
    db.session.commit()
    return len(ids)
