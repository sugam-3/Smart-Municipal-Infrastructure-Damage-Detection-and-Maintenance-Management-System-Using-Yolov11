"""Dashboard figures. Every number is counted from the database when asked for."""
from flask import current_app
from sqlalchemy import func, select
from sqlalchemy.orm import selectinload

from app import constants as c
from app.extensions import db
from app.models import AuditLog, Inspection, MaintenanceTask, Report, User
from app.utils.time import utcnow

LIVE = Inspection.deleted_at.is_(None)
OPEN_TASKS = ("pending", "assigned", "in_progress")
SERIOUS = ("High", "Critical")
NEEDS_REVIEW = ("completed", "failed")


def _count(table, *where):
    return db.session.scalar(select(func.count()).select_from(table).where(*where))


def _grouped(column, *where):
    rows = db.session.execute(select(column, func.count()).where(*where).group_by(column)).all()
    return {key: number for key, number in rows}


def _month_start(now, back=0):
    year, month = now.year, now.month - back
    while month < 1:
        year, month = year - 1, month + 12
    return now.replace(year=year, month=month, day=1, hour=0, minute=0, second=0, microsecond=0)


def _overdue(*extra):
    return (MaintenanceTask.due_date < utcnow().date(),
            MaintenanceTask.status.in_(("assigned", "in_progress")), *extra)


def engineer(user):
    month = _month_start(utcnow())
    stats = {
        "inspections_this_month": _count(Inspection, LIVE, Inspection.created_at >= month),
        "my_inspections_this_month": _count(
            Inspection, LIVE, Inspection.created_at >= month, Inspection.engineer_id == user.id),
        "awaiting_review": _count(Inspection, LIVE, Inspection.status.in_(NEEDS_REVIEW)),
        "serious_awaiting_review": _count(
            Inspection, LIVE, Inspection.status == "completed",
            Inspection.overall_severity.in_(SERIOUS)),
        "tasks_pending_assignment": _count(MaintenanceTask, MaintenanceTask.status == "pending"),
        "tasks_overdue": _count(MaintenanceTask, *_overdue()),
    }
    latest = select(Inspection).where(LIVE).options(selectinload(Inspection.engineer))
    queue = db.session.scalars(
        latest.where(Inspection.status.in_(NEEDS_REVIEW))
        .order_by(Inspection.created_at.desc(), Inspection.id.desc()).limit(5)).all()
    recent = db.session.scalars(
        latest.order_by(Inspection.created_at.desc(), Inspection.id.desc()).limit(5)).all()
    return {"stats": stats, "review_queue": queue, "recent": recent}


def maintenance(user):
    mine = MaintenanceTask.assigned_to == user.id
    month = _month_start(utcnow())
    stats = {
        "assigned": _count(MaintenanceTask, mine, MaintenanceTask.status == "assigned"),
        "in_progress": _count(MaintenanceTask, mine, MaintenanceTask.status == "in_progress"),
        "completed_this_month": _count(
            MaintenanceTask, mine, MaintenanceTask.status == "completed",
            MaintenanceTask.completed_at >= month),
        "overdue": _count(MaintenanceTask, mine, *_overdue()),
    }
    load = (selectinload(MaintenanceTask.inspection), selectinload(MaintenanceTask.officer))
    next_up = db.session.scalars(
        select(MaintenanceTask).where(mine, MaintenanceTask.status.in_(("assigned", "in_progress")))
        .options(*load)
        .order_by(MaintenanceTask.due_date.is_(None), MaintenanceTask.due_date, MaintenanceTask.id)
        .limit(5)).all()
    done = db.session.scalars(
        select(MaintenanceTask).where(mine, MaintenanceTask.status == "completed")
        .options(*load).order_by(MaintenanceTask.completed_at.desc()).limit(5)).all()
    return {"stats": stats, "next_up": next_up, "recently_completed": done}


def admin():
    now = utcnow()
    by_severity = {level: 0 for level in c.SEVERITIES}
    by_severity["None"] = 0
    for level, number in _grouped(Inspection.overall_severity, LIVE).items():
        by_severity[level or "None"] = number
    by_status = {s: 0 for s in c.INSPECTION_STATUSES}
    by_status.update(_grouped(Inspection.status, LIVE))
    by_category = {k: 0 for k in c.CATEGORIES}
    by_category.update(_grouped(Inspection.category, LIVE))
    by_role = {r: 0 for r in c.ROLES}
    by_role.update(_grouped(User.role, User.account_status == "active", User.role.is_not(None)))
    task_status = {s: 0 for s in c.TASK_STATUSES}
    task_status.update(_grouped(MaintenanceTask.status))

    serious = func.sum(db.case((Inspection.overall_severity.in_(SERIOUS), 1), else_=0))
    ward_rows = db.session.execute(
        select(Inspection.ward_no, func.count(), serious)
        .where(LIVE, Inspection.ward_no.is_not(None)).group_by(Inspection.ward_no)
        .order_by(func.count().desc(), Inspection.ward_no).limit(10)).all()

    start = _month_start(now, back=5)
    made = _grouped(func.date_format(Inspection.created_at, "%Y-%m"),
                    LIVE, Inspection.created_at >= start)
    done = _grouped(func.date_format(MaintenanceTask.completed_at, "%Y-%m"),
                    MaintenanceTask.completed_at >= start)
    trend = []
    for back in range(5, -1, -1):
        key = _month_start(now, back).strftime("%Y-%m")
        trend.append({"month": key, "inspections": made.get(key, 0), "tasks_completed": done.get(key, 0)})

    activity = db.session.scalars(
        select(AuditLog).options(selectinload(AuditLog.actor))
        .order_by(AuditLog.id.desc()).limit(8)).all()
    provider = current_app.config["DETECTION_PROVIDER"]
    return {
        "users": {"active_by_role": by_role,
                  "pending_approval": _count(User, User.account_status == "pending"),
                  "disabled": _count(User, User.account_status == "disabled")},
        "inspections": {"total": sum(by_category.values()), "by_category": by_category,
                        "by_severity": by_severity, "by_status": by_status,
                        "no_ward": _count(Inspection, LIVE, Inspection.ward_no.is_(None))},
        "wards": [{"ward_no": w, "inspections": n, "serious": int(s or 0)} for w, n, s in ward_rows],
        "tasks": {"by_status": task_status, "overdue": _count(MaintenanceTask, *_overdue())},
        "reports": {"inspections_with_reports": db.session.scalar(
            select(func.count(func.distinct(Report.inspection_id))))},
        "trend": trend,
        "recent_activity": activity,
        "system": {"detection_provider": provider, "detection_is_simulated": provider == "mock"},
    }
