from sqlalchemy.orm import validates

from app import constants as c
from app.extensions import db
from app.models.base import created_at_column, one_of, user_fk
from app.utils.time import utcnow


class DetectionRun(db.Model):
    """One execution of a detection provider on one photo."""

    __tablename__ = "detection_runs"
    __table_args__ = (one_of("status", c.RUN_STATUSES),)

    id = db.Column(db.Integer, primary_key=True)
    inspection_id = db.Column(db.ForeignKey("inspections.id"), nullable=False)
    image_id = db.Column(db.ForeignKey("images.id"), nullable=False)
    provider = db.Column(db.String(30), nullable=False)
    model_name = db.Column(db.String(60), nullable=False)
    model_version = db.Column(db.String(30), nullable=False)
    is_simulated = db.Column(db.Boolean, nullable=False)
    status = db.Column(db.String(20), nullable=False)
    error_message = db.Column(db.String(500))
    started_at = db.Column(db.DateTime, nullable=False, default=utcnow)
    finished_at = db.Column(db.DateTime)

    inspection = db.relationship("Inspection", back_populates="detection_runs")
    image = db.relationship("Image")
    detections = db.relationship("Detection", back_populates="run")


class Detection(db.Model):
    """One damage box found in a photo."""

    __tablename__ = "detections"
    __table_args__ = (
        one_of("severity", c.SEVERITIES),
        one_of("system_severity", c.SEVERITIES),
        one_of("severity_source", c.SEVERITY_SOURCES),
        db.CheckConstraint("confidence BETWEEN 0 AND 1", name="confidence_range"),
        db.CheckConstraint(
            "x1 >= 0 AND y1 >= 0 AND x2 > x1 AND y2 > y1", name="box_valid"
        ),
    )

    id = db.Column(db.Integer, primary_key=True)
    run_id = db.Column(db.ForeignKey("detection_runs.id"), nullable=False)
    class_name = db.Column(db.String(30), nullable=False)
    confidence = db.Column(db.Numeric(5, 4), nullable=False)
    # Pixels of the stored photo, origin at the top left.
    x1 = db.Column(db.Integer, nullable=False)
    y1 = db.Column(db.Integer, nullable=False)
    x2 = db.Column(db.Integer, nullable=False)
    y2 = db.Column(db.Integer, nullable=False)
    # Outline of the damage, [[x, y], ...] in the same pixels. Empty for a box-only detector.
    polygon_json = db.Column(db.JSON)
    severity = db.Column(db.String(10), nullable=False)  # current value
    system_severity = db.Column(db.String(10), nullable=False)  # what rules gave
    severity_source = db.Column(db.String(10), nullable=False, default="rule")
    created_at = created_at_column()

    run = db.relationship("DetectionRun", back_populates="detections")
    severity_changes = db.relationship(
        "SeverityChange", back_populates="detection", order_by="SeverityChange.id"
    )

    @validates("class_name")
    def validate_class_name(self, key, value):
        if value not in c.DAMAGE_CLASSES:
            raise ValueError(f"Unknown damage class: {value}")
        return value


class SeverityChange(db.Model):
    """Who changed a severity by hand, and why."""

    __tablename__ = "severity_changes"
    __table_args__ = (
        one_of("old_severity", c.SEVERITIES),
        one_of("new_severity", c.SEVERITIES),
    )

    id = db.Column(db.Integer, primary_key=True)
    detection_id = db.Column(db.ForeignKey("detections.id"), nullable=False)
    old_severity = db.Column(db.String(10), nullable=False)
    new_severity = db.Column(db.String(10), nullable=False)
    changed_by = user_fk()
    reason = db.Column(db.String(500), nullable=False)
    created_at = created_at_column()

    detection = db.relationship("Detection", back_populates="severity_changes")
    user = db.relationship("User")
