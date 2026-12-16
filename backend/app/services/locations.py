"""Map markers: where damage was found, filtered to what the user may see."""
from sqlalchemy import func, select
from sqlalchemy.orm import selectinload

from app.extensions import db
from app.models import Inspection, MaintenanceTask


def list_markers(user, min_lat=None, min_lng=None, max_lat=None, max_lng=None,
                 severity=None, status=None, category=None, task_status=None,
                 ward_no=None, limit=500):
    query = select(Inspection).where(Inspection.deleted_at.is_(None))
    if user.role == "officer":
        query = query.where(Inspection.id.in_(
            select(MaintenanceTask.inspection_id).where(MaintenanceTask.assigned_to == user.id)))
    if min_lat is not None:
        query = query.where(Inspection.latitude.between(min_lat, max_lat),
                            Inspection.longitude.between(min_lng, max_lng))
    if severity:
        query = query.where(Inspection.overall_severity == severity)
    if status:
        query = query.where(Inspection.status == status)
    if category:
        query = query.where(Inspection.category == category)
    if ward_no:
        query = query.where(Inspection.ward_no == ward_no)
    if task_status:
        query = query.where(Inspection.id.in_(
            select(MaintenanceTask.inspection_id).where(MaintenanceTask.status == task_status)))

    total = db.session.scalar(select(func.count()).select_from(query.subquery()))
    rows = db.session.scalars(
        query.options(selectinload(Inspection.tasks))
        .order_by(Inspection.created_at.desc(), Inspection.id.desc())
        .limit(limit)
    ).all()

    markers = []
    for inspection in rows:
        tasks = inspection.tasks
        if user.role == "officer":
            tasks = [t for t in tasks if t.assigned_to == user.id]
        markers.append({
            **{name: getattr(inspection, name) for name in (
                "id", "reference_code", "latitude", "longitude", "category", "status",
                "overall_severity", "ward_no", "address", "captured_at")},
            "task": max(tasks, key=lambda t: t.id) if tasks else None,
        })
    return markers, {"returned": len(markers), "total": total, "truncated": total > len(markers)}
