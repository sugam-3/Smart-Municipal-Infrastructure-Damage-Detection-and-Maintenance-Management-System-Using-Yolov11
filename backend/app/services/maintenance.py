"""Maintenance rules: creating, assigning and moving a task through its life."""
from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import selectinload
from uuid import uuid4

from app.extensions import db
from app.models import Image, Inspection, MaintenanceTask, TaskStatusHistory, User
from app.services import audit, repair_check, rules
from app.services import images as image_service
from app.utils.errors import ApiError
from app.utils.pagination import paginate
from app.utils.time import utcnow

OPEN = ("pending", "assigned", "in_progress")
PRIORITY_FOR = {"Low": "low", "Medium": "normal", "High": "high", "Critical": "urgent"}
MAX_REPAIR_PHOTOS = 5


def _find(task_id, lock=False):
    task = db.session.get(MaintenanceTask, task_id, with_for_update=lock or None)
    if task is None or task.inspection.deleted_at is not None:
        raise ApiError(404, "task_not_found", "That task does not exist.")
    return task


def _is_assigned(user, task):
    return user.role == "officer" and task.assigned_to == user.id


def _can_see(user, task):
    return user.role != "officer" or task.assigned_to == user.id


def allowed_actions(user, task):
    if user.role == "officer":
        if not _is_assigned(user, task):
            return []
        return {"assigned": ["start"], "in_progress": ["add_photo", "complete"]}.get(task.status, [])
    actions = {
        "pending": ["assign", "edit", "cancel"],
        "assigned": ["reassign", "edit", "cancel"],
        "in_progress": ["edit", "add_photo", "cancel"],
        "completed": ["verify"],
    }
    return actions.get(task.status, [])


def view(user, task):
    data = {name: getattr(task, name) for name in (
        "id", "reference_code", "status", "priority", "due_date", "inspection", "officer",
        "created_at", "instructions", "repair_remarks", "completed_at", "approved_at",
        "creator", "approver", "history", "images", "verification_outcome",
    )}
    data["verification"] = repair_check.describe(task)
    data["allowed_actions"] = allowed_actions(user, task)
    return data


def get_task(user, task_id):
    task = _find(task_id)
    if not _can_see(user, task):
        raise ApiError(403, "forbidden", "You can only open your own tasks.")
    return view(user, task)


def list_tasks(user, page, per_page, status=None, priority=None, assigned_to=None,
               inspection_id=None, q=None):
    query = (
        select(MaintenanceTask)
        .join(Inspection, Inspection.id == MaintenanceTask.inspection_id)
        .where(Inspection.deleted_at.is_(None))
        .options(selectinload(MaintenanceTask.inspection), selectinload(MaintenanceTask.officer))
    )
    if user.role == "officer":
        query = query.where(MaintenanceTask.assigned_to == user.id)
    elif assigned_to:
        query = query.where(MaintenanceTask.assigned_to == assigned_to)
    if status:
        query = query.where(MaintenanceTask.status == status)
    if priority:
        query = query.where(MaintenanceTask.priority == priority)
    if inspection_id:
        query = query.where(MaintenanceTask.inspection_id == inspection_id)
    if q:
        query = query.where(MaintenanceTask.reference_code.contains(q, autoescape=True))
    query = query.order_by(MaintenanceTask.id.desc())
    return paginate(query, page, per_page)


def _history(task, user, to_status, note=None, from_status=None):
    task.history.append(TaskStatusHistory(
        from_status=from_status if from_status is not None else task.status,
        to_status=to_status, changed_by=user.id, note=note,
    ))


def _officer(officer_id):
    officer = db.session.get(User, officer_id)
    if officer is None or officer.role != "officer" or officer.account_status != "active":
        raise ApiError(422, "validation_failed", "Check the highlighted fields.",
                       {"assigned_to": ["Choose an active maintenance officer."]})
    return officer


def _assign(task, user, officer):
    """Approve the task and give it to an officer."""
    was = task.status
    task.assigned_to = officer.id
    if was == "pending":
        task.approved_by, task.approved_at = user.id, utcnow()
        _history(task, user, "assigned", f"Assigned to {officer.full_name}")
        task.status = "assigned"
    else:
        _history(task, user, was, f"Reassigned to {officer.full_name}")


def _next_code(task):
    """MT-year-number, continuing after the highest number already used."""
    year = utcnow().year
    prefix = f"MT-{year}-"
    highest = db.session.scalar(
        select(func.max(func.cast(func.substr(MaintenanceTask.reference_code, len(prefix) + 1),
                                  db.Integer)))
        .where(MaintenanceTask.reference_code.like(prefix + "%"),
               MaintenanceTask.id != task.id)
    )
    return f"{prefix}{(highest or 0) + 1:04d}"


def create_task(user, data):
    inspection = db.session.get(Inspection, data["inspection_id"], with_for_update=True)
    if inspection is None or inspection.deleted_at is not None:
        raise ApiError(404, "inspection_not_found", "That inspection does not exist.")
    if inspection.status != "reviewed":
        raise ApiError(409, "not_reviewed", "Review the inspection before requesting maintenance.")
    if inspection.review_outcome != "maintenance_required":
        raise ApiError(409, "no_repair_needed", "This inspection was closed without repair.")
    if db.session.scalar(select(MaintenanceTask.id).where(
            MaintenanceTask.inspection_id == inspection.id,
            MaintenanceTask.status.in_(OPEN)).limit(1)):
        raise ApiError(409, "task_exists", "This inspection already has an open task.")
    officer = _officer(data["assigned_to"]) if data.get("assigned_to") else None

    task = MaintenanceTask(
        reference_code=f"TMP-{uuid4().hex[:16]}", inspection=inspection, created_by=user.id,
        priority=data.get("priority") or (rules.priority(inspection) or {}).get("level")
        or PRIORITY_FOR.get(inspection.overall_severity, "normal"),
        status="pending", instructions=data["instructions"], due_date=data["due_date"],
    )
    db.session.add(task)
    db.session.flush()
    task.reference_code = _next_code(task)
    task.history.append(TaskStatusHistory(from_status=None, to_status="pending", changed_by=user.id))
    if officer:
        _assign(task, user, officer)
    audit.record(user, "task_created", "task", task.id, {"inspection": inspection.id})
    try:
        db.session.commit()
    except IntegrityError:
        db.session.rollback()
        raise ApiError(409, "try_again", "Two tasks were created at once. Please try again.")
    return view(user, task)


def update_task(user, task_id, changes):
    task = _find(task_id, lock=True)
    if task.status in ("completed", "cancelled"):
        raise ApiError(409, "task_closed", "A finished or cancelled task cannot be changed.")
    officer_id = changes.pop("assigned_to", None)
    if officer_id is not None and officer_id != task.assigned_to:
        if task.status == "in_progress":
            raise ApiError(409, "in_progress", "Work has started. Cancel the task and create a new one.")
        _assign(task, user, _officer(officer_id))
    for name, value in changes.items():
        setattr(task, name, value)
    audit.record(user, "task_updated", "task", task.id,
                 {"changed": sorted(changes) + (["assigned_to"] if officer_id else [])})
    db.session.commit()
    return view(user, task)


def _photo_count(task):
    return db.session.scalar(select(func.count(Image.id)).where(Image.task_id == task.id))


def change_status(user, task_id, new, note=None, repair_remarks=None):
    task = _find(task_id, lock=True)
    if user.role == "officer":
        if not _is_assigned(user, task):
            raise ApiError(403, "forbidden", "You can only change your own tasks.")
        if new == "cancelled":
            raise ApiError(403, "forbidden", "Only an engineer or administrator can cancel a task.")
    elif new != "cancelled":
        raise ApiError(403, "forbidden", "Only the assigned officer can start or complete work.")

    if new == "in_progress" and task.status != "assigned":
        raise ApiError(409, "invalid_transition", "Only an assigned task can be started.")
    if new == "completed":
        if task.status != "in_progress":
            raise ApiError(409, "invalid_transition", "Start the task before completing it.")
        if not repair_remarks:
            raise ApiError(422, "validation_failed", "Check the highlighted fields.",
                           {"repair_remarks": ["Describe the repair that was done."]})
        if _photo_count(task) < 1:
            raise ApiError(409, "photo_required", "Add at least one photo of the finished repair.")
    if new == "cancelled":
        if task.status in ("completed", "cancelled"):
            raise ApiError(409, "invalid_transition", "This task is already closed.")
        if not note:
            raise ApiError(422, "validation_failed", "Check the highlighted fields.",
                           {"note": ["Say why the task is cancelled."]})

    _history(task, user, new, note)
    task.status = new
    if new == "completed":
        task.completed_at = utcnow()
        task.repair_remarks = repair_remarks
        repair_check.run(user, task)
    audit.record(user, "task_status_changed", "task", task.id, {"to": new})
    db.session.commit()
    return view(user, task)


def add_photo(user, task_id, upload, location=None):
    photo = image_service.prepare(upload)  # refuse a bad file before locking anything
    task = _find(task_id, lock=True)
    if not (_is_assigned(user, task) or user.role in ("engineer", "admin")):
        raise ApiError(403, "forbidden", "You can only add photos to your own tasks.")
    if task.status != "in_progress":
        raise ApiError(409, "not_in_progress", "Photos can be added while the task is in progress.")
    if _photo_count(task) >= MAX_REPAIR_PHOTOS:
        raise ApiError(409, "too_many_photos", f"A task can have at most {MAX_REPAIR_PHOTOS} photos.")
    place = {}
    if location and location.get("latitude") is not None:
        place = {"latitude": location["latitude"], "longitude": location["longitude"],
                 "gps_accuracy_m": location.get("gps_accuracy_m")}
    image = image_service.store(photo, user, kind="post_repair", task=task, **place)
    audit.record(user, "task_photo_added", "task", task.id)
    try:
        db.session.commit()
    except Exception:
        db.session.rollback()
        image_service.remove_file(image)
        raise
    return view(user, task)


def verify_again(user, task_id):
    task = _find(task_id, lock=True)
    repair_check.rerun(user, task)
    db.session.commit()
    return view(user, task)
