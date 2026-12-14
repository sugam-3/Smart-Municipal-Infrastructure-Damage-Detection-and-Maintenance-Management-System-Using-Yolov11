"""Importing this package registers every table with SQLAlchemy."""
from app.models.audit import AuditLog
from app.models.detection import Detection, DetectionRun, SeverityChange
from app.models.inspection import Image, Inspection
from app.models.maintenance import MaintenanceTask, TaskStatusHistory
from app.models.report import Report
from app.models.user import User

__all__ = [
    "AuditLog",
    "Detection",
    "DetectionRun",
    "Image",
    "Inspection",
    "MaintenanceTask",
    "Report",
    "SeverityChange",
    "TaskStatusHistory",
    "User",
]
