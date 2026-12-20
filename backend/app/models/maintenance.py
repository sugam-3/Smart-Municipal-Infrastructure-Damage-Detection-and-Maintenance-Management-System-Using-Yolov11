from app import constants as c
from app.extensions import db
from app.models.base import (
    created_at_column,
    one_of,
    updated_at_column,
    user_fk,
)


class MaintenanceTask(db.Model):
    __tablename__ = "maintenance_tasks"
    __table_args__ = (
        one_of("status", c.TASK_STATUSES),
        one_of("priority", c.TASK_PRIORITIES),
        db.CheckConstraint(
            "verification_outcome IS NULL OR verification_outcome IN ('verified', 'flagged', 'needs_review')",
            name="verification_outcome_valid",
        ),
        db.Index(None, "assigned_to", "status"),
    )

    id = db.Column(db.Integer, primary_key=True)
    reference_code = db.Column(db.String(20), nullable=False, unique=True)
    inspection_id = db.Column(db.ForeignKey("inspections.id"), nullable=False)
    created_by = user_fk()
    approved_by = user_fk(nullable=True)
    approved_at = db.Column(db.DateTime)
    assigned_to = user_fk(nullable=True)
    priority = db.Column(db.String(10), nullable=False, default="normal")
    status = db.Column(db.String(20), nullable=False, default="pending")
    instructions = db.Column(db.Text)
    repair_remarks = db.Column(db.Text)
    due_date = db.Column(db.Date)
    completed_at = db.Column(db.DateTime)
    # Repair checks made when the task was completed (see services/repair_check.py).
    verification_outcome = db.Column(db.String(15))
    verification_json = db.Column(db.JSON)
    verified_at = db.Column(db.DateTime)
    created_at = created_at_column()
    updated_at = updated_at_column()

    inspection = db.relationship("Inspection", back_populates="tasks")
    creator = db.relationship("User", foreign_keys=[created_by])
    approver = db.relationship("User", foreign_keys=[approved_by])
    officer = db.relationship("User", foreign_keys=[assigned_to])
    images = db.relationship("Image", back_populates="task")
    history = db.relationship(
        "TaskStatusHistory", back_populates="task", order_by="TaskStatusHistory.id"
    )


class TaskStatusHistory(db.Model):
    """One row for every status change; rows are never edited."""

    __tablename__ = "task_status_history"
    __table_args__ = (
        one_of("from_status", c.TASK_STATUSES),
        one_of("to_status", c.TASK_STATUSES),
    )

    id = db.Column(db.Integer, primary_key=True)
    task_id = db.Column(db.ForeignKey("maintenance_tasks.id"), nullable=False)
    from_status = db.Column(db.String(20))  # empty for the first entry
    to_status = db.Column(db.String(20), nullable=False)
    changed_by = user_fk()
    note = db.Column(db.String(500))
    created_at = created_at_column()

    task = db.relationship("MaintenanceTask", back_populates="history")
    user = db.relationship("User")
