"""Inspection rules: who may see, change and review one."""
from uuid import uuid4

from flask import current_app
from sqlalchemy import or_, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import selectinload

from app.extensions import db
from app.models import Inspection, MaintenanceTask
from app.services import audit
from app.services import measurement, rules, summary, surroundings
from app.services import detection as detection_service
from app.services import reports as report_service
from app.services import images as image_service
from app.utils.errors import ApiError
from app.utils.pagination import paginate
from app.utils.time import utcnow

# Detection must have finished (or failed) before an engineer can review.
REVIEWABLE = ("completed", "failed")


def _forbidden(message):
    return ApiError(403, "forbidden", message)


def _find(inspection_id, lock=False):
    """Load one inspection. `lock` stops two people changing it at once."""
    inspection = db.session.get(Inspection, inspection_id, with_for_update=lock or None)
    if inspection is None or inspection.deleted_at is not None:
        raise ApiError(404, "inspection_not_found", "That inspection does not exist.")
    return inspection


def _is_owner_or_admin(user, inspection):
    return user.role == "admin" or (
        user.role == "engineer" and inspection.engineer_id == user.id
    )


def view(user, inspection):
    """The inspection plus what this user is allowed to do with it."""
    tasks = inspection.tasks
    if user.role == "officer":
        tasks = [t for t in tasks if t.assigned_to == user.id]
    data = {
        name: getattr(inspection, name)
        for name in (
            "id", "reference_code", "category", "status", "detection_status",
            "overall_severity", "latitude", "longitude", "ward_no", "address",
            "engineer", "captured_at", "created_at", "description",
            "location_source", "gps_accuracy_m", "review_outcome",
            "review_remarks", "reviewer", "reviewed_at", "updated_at",
        )
    }
    data["tasks"] = tasks
    data["images"] = inspection.images
    data["calibration"] = measurement.describe(inspection)
    data["priority"] = rules.priority(inspection)
    data["context"] = surroundings.describe(inspection)
    data["context_available"] = current_app.config["OSM_CONTEXT_ENABLED"]
    data["summary"] = summary.describe(inspection)
    data["llm_available"] = current_app.config["LLM_DRAFT_ENABLED"]
    data["can_edit"] = (
        _is_owner_or_admin(user, inspection) and inspection.status != "reviewed"
    )
    data["can_review"] = user.role == "engineer" and inspection.status in REVIEWABLE
    return data


def get_inspection(user, inspection_id):
    inspection = _find(inspection_id)
    if user.role == "officer" and not any(
        t.assigned_to == user.id for t in inspection.tasks
    ):
        raise _forbidden("You can only open inspections for your own tasks.")
    return view(user, inspection)


def list_inspections(user, page, per_page, mine=False, status=None, category=None,
                     severity=None, ward_no=None, q=None):
    query = (
        select(Inspection)
        .options(selectinload(Inspection.engineer))
        .where(Inspection.deleted_at.is_(None))
    )
    if mine:
        query = query.where(Inspection.engineer_id == user.id)
    if status:
        query = query.where(Inspection.status == status)
    if category:
        query = query.where(Inspection.category == category)
    if severity:
        query = query.where(Inspection.overall_severity == severity)
    if ward_no:
        query = query.where(Inspection.ward_no == ward_no)
    if q:
        query = query.where(
            or_(
                Inspection.reference_code.contains(q, autoescape=True),
                Inspection.address.contains(q, autoescape=True),
            )
        )
    query = query.order_by(Inspection.created_at.desc(), Inspection.id.desc())
    return paginate(query, page, per_page)


def _already_sent(engineer, request_id):
    """The record made by an earlier attempt of the same request, if any."""
    existing = db.session.scalar(
        select(Inspection).where(Inspection.client_request_id == request_id)
    )
    if existing is None:
        return None
    if existing.engineer_id != engineer.id or existing.deleted_at is not None:
        raise ApiError(409, "duplicate_request", "This request ID was already used.")
    return existing


def create_inspection(engineer, data, upload):
    """Returns (inspection, created). A retried request creates nothing new."""
    request_id = data.pop("client_request_id", None)
    request_id = str(request_id) if request_id else None
    if request_id:
        existing = _already_sent(engineer, request_id)
        if existing:
            return view(engineer, existing), False

    photo = image_service.prepare(upload)  # refuse a bad file before saving anything
    if data["location_source"] == "manual":
        data["gps_accuracy_m"] = None
    inspection = Inspection(
        # Replaced below, once the database has given the row its number.
        reference_code=f"TMP-{uuid4().hex[:16]}",
        engineer=engineer,
        client_request_id=request_id,
        **data,
    )
    db.session.add(inspection)
    try:
        db.session.flush()
    except IntegrityError:  # the same request arrived twice at the same moment
        db.session.rollback()
        existing = request_id and _already_sent(engineer, request_id)
        if not existing:
            raise
        return view(engineer, existing), False

    inspection.reference_code = f"INS-{utcnow().year}-{inspection.id:04d}"
    image = image_service.store(photo, engineer, inspection=inspection)
    audit.record(engineer, "inspection_created", "inspection", inspection.id)
    try:
        db.session.commit()
    except Exception:
        db.session.rollback()
        image_service.remove_file(image)
        raise
    # Analyse straight away, so the engineer gets the result in the same reply.
    detection_service.run_detection(engineer, inspection)
    return view(engineer, inspection), True


def update_inspection(user, inspection_id, changes):
    inspection = _find(inspection_id, lock=True)
    if not _is_owner_or_admin(user, inspection):
        raise _forbidden("You can only edit your own inspections.")
    if inspection.status == "reviewed":
        raise ApiError(409, "already_reviewed", "A reviewed inspection cannot be edited.")
    category = changes.get("category", inspection.category)
    if category != inspection.category and inspection.detection_runs:
        raise ApiError(
            409,
            "category_locked",
            "Damage detection already ran for this category. Create a new inspection.",
        )

    for name, value in changes.items():
        setattr(inspection, name, value)
    if inspection.location_source == "manual":
        inspection.gps_accuracy_m = None

    audit.record(user, "inspection_updated", "inspection", inspection.id,
                 {"changed": sorted(changes)})
    db.session.commit()
    return view(user, inspection)


def delete_inspection(user, inspection_id):
    """Hide the record. The row stays, so history is not lost."""
    inspection = _find(inspection_id, lock=True)
    if not _is_owner_or_admin(user, inspection):
        raise _forbidden("You can only delete your own inspections.")
    if inspection.status == "reviewed" and user.role != "admin":
        raise ApiError(409, "already_reviewed",
                       "Only an administrator can delete a reviewed inspection.")
    has_tasks = db.session.scalar(
        select(MaintenanceTask.id)
        .where(MaintenanceTask.inspection_id == inspection.id)
        .limit(1)
    )
    if has_tasks:
        raise ApiError(409, "has_tasks",
                       "This inspection has maintenance work and cannot be deleted.")
    inspection.deleted_at = utcnow()
    audit.record(user, "inspection_deleted", "inspection", inspection.id)
    db.session.commit()


def load_for_detection(user, inspection_id):
    """Lock the inspection for a new detection run (owner or administrator)."""
    inspection = _find(inspection_id, lock=True)
    if not _is_owner_or_admin(user, inspection):
        raise _forbidden("You can only analyse your own inspections.")
    if inspection.status == "reviewed":
        raise ApiError(409, "already_reviewed", "A reviewed inspection cannot be analysed again.")
    if inspection.status in ("completed", "processing"):
        raise ApiError(409, "already_detected", "Detection already finished for this inspection.")
    return inspection


def load_for_reading(user, inspection_id):
    get_inspection(user, inspection_id)  # applies the officer restriction
    return _find(inspection_id)


def review_inspection(user, inspection_id, outcome, remarks=None):
    inspection = _find(inspection_id, lock=True)
    if inspection.status == "reviewed":
        raise ApiError(409, "already_reviewed", "This inspection was already reviewed.")
    if inspection.status not in REVIEWABLE:
        raise ApiError(409, "not_ready", "Damage detection has not finished yet.")
    inspection.status = "reviewed"
    inspection.review_outcome = outcome
    inspection.review_remarks = remarks
    inspection.reviewer = user
    inspection.reviewed_at = utcnow()
    db.session.flush()
    report_service.create_snapshot(user, inspection)
    audit.record(user, "inspection_reviewed", "inspection", inspection.id,
                 {"outcome": outcome})
    db.session.commit()
    return view(user, inspection)


def set_scale(user, inspection_id, **mark):
    inspection = _find(inspection_id, lock=True)
    measurement.set_scale(user, inspection, **mark)
    db.session.commit()
    return view(user, inspection)


def fetch_context(user, inspection_id):
    inspection = _find(inspection_id, lock=True)
    surroundings.fetch(user, inspection)
    db.session.commit()
    return view(user, inspection)


def draft_summary(user, inspection_id):
    return summary.draft(user, _find(inspection_id))


def save_summary(user, inspection_id, text, source):
    inspection = _find(inspection_id, lock=True)
    summary.save(user, inspection, text, source)
    db.session.commit()
    return view(user, inspection)


def clear_scale(user, inspection_id):
    inspection = _find(inspection_id, lock=True)
    measurement.clear_scale(user, inspection)
    db.session.commit()
    return view(user, inspection)
