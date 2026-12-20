from sqlalchemy.orm import validates

from app import constants as c
from app.extensions import db
from app.models.base import (
    created_at_column,
    one_of,
    updated_at_column,
    user_fk,
)
from app.utils.time import utcnow


class Inspection(db.Model):
    __tablename__ = "inspections"
    __table_args__ = (
        one_of("status", c.INSPECTION_STATUSES),
        one_of("detection_status", c.DETECTION_STATUSES),
        one_of("overall_severity", c.SEVERITIES),
        one_of("review_outcome", c.REVIEW_OUTCOMES),
        one_of("location_source", c.LOCATION_SOURCES),
        db.CheckConstraint("latitude BETWEEN -90 AND 90", name="latitude_range"),
        db.CheckConstraint("longitude BETWEEN -180 AND 180", name="longitude_range"),
        db.CheckConstraint("ward_no > 0", name="ward_positive"),
        # The scale is either fully set or not set at all.
        db.CheckConstraint(
            "(calibration_x1 IS NULL) = (calibration_y1 IS NULL)"
            " AND (calibration_x1 IS NULL) = (calibration_x2 IS NULL)"
            " AND (calibration_x1 IS NULL) = (calibration_y2 IS NULL)"
            " AND (calibration_x1 IS NULL) = (calibration_length_mm IS NULL)"
            " AND (calibration_x1 IS NULL) = (calibration_by IS NULL)"
            " AND (calibration_x1 IS NULL) = (calibration_at IS NULL)",
            name="calibration_complete",
        ),
        db.CheckConstraint(
            "calibration_length_mm IS NULL OR calibration_length_mm > 0",
            name="calibration_length_positive",
        ),
        db.Index(None, "engineer_id", "created_at"),
        db.Index(None, "status", "overall_severity"),
        db.Index(None, "latitude", "longitude"),
    )

    id = db.Column(db.Integer, primary_key=True)
    reference_code = db.Column(db.String(20), nullable=False, unique=True)
    engineer_id = user_fk()
    category = db.Column(db.String(20), nullable=False)
    description = db.Column(db.Text)

    latitude = db.Column(db.Numeric(9, 6), nullable=False)
    longitude = db.Column(db.Numeric(9, 6), nullable=False)
    gps_accuracy_m = db.Column(db.Numeric(8, 2))
    location_source = db.Column(db.String(10), nullable=False)
    ward_no = db.Column(db.SmallInteger)
    address = db.Column(db.String(255))

    status = db.Column(db.String(20), nullable=False, default="submitted")
    detection_status = db.Column(db.String(20), nullable=False, default="pending")
    overall_severity = db.Column(db.String(10))

    review_outcome = db.Column(db.String(30))
    review_remarks = db.Column(db.Text)
    reviewed_by = user_fk(nullable=True)
    reviewed_at = db.Column(db.DateTime)

    # Scale for measuring: two points marked on the inspection photo (pixels of the stored
    # photo) that are a known real distance apart, such as the ends of a ruler.
    calibration_x1 = db.Column(db.Integer)
    calibration_y1 = db.Column(db.Integer)
    calibration_x2 = db.Column(db.Integer)
    calibration_y2 = db.Column(db.Integer)
    calibration_length_mm = db.Column(db.Numeric(8, 1))
    calibration_by = user_fk(nullable=True)
    calibration_at = db.Column(db.DateTime)
    # Roads and places nearby, from OpenStreetMap (see services/surroundings.py).
    context_json = db.Column(db.JSON)
    context_fetched_at = db.Column(db.DateTime)
    # The engineer's written summary. ai_assisted records that the starting draft came from Gemini.
    summary_text = db.Column(db.Text)
    summary_ai_assisted = db.Column(db.Boolean, nullable=False, default=False, server_default="0")
    summary_by = user_fk(nullable=True)
    summary_at = db.Column(db.DateTime)

    # Sent by the app so a retried upload does not create a second inspection.
    client_request_id = db.Column(db.String(36), unique=True)
    captured_at = db.Column(db.DateTime, nullable=False, default=utcnow)
    created_at = created_at_column()
    updated_at = updated_at_column()
    deleted_at = db.Column(db.DateTime)  # set instead of removing the row

    engineer = db.relationship("User", foreign_keys=[engineer_id])
    reviewer = db.relationship("User", foreign_keys=[reviewed_by])
    calibrated_by = db.relationship("User", foreign_keys=[calibration_by])
    summarised_by = db.relationship("User", foreign_keys=[summary_by])
    images = db.relationship("Image", back_populates="inspection")
    detection_runs = db.relationship(
        "DetectionRun", back_populates="inspection", order_by="DetectionRun.id"
    )
    tasks = db.relationship("MaintenanceTask", back_populates="inspection")
    reports = db.relationship(
        "Report", back_populates="inspection", order_by="Report.version"
    )

    @validates("category")
    def validate_category(self, key, value):
        if value not in c.CATEGORIES:
            raise ValueError(f"Unknown category: {value}")
        return value


class Image(db.Model):
    __tablename__ = "images"
    __table_args__ = (
        one_of("kind", c.IMAGE_KINDS),
        # Exactly one owner: an inspection or a maintenance task.
        db.CheckConstraint(
            "(inspection_id IS NULL) <> (task_id IS NULL)", name="one_owner"
        ),
        db.CheckConstraint(
            "(latitude IS NULL) = (longitude IS NULL)"
            " AND (latitude IS NULL OR (latitude BETWEEN -90 AND 90 AND longitude BETWEEN -180 AND 180))",
            name="photo_location_valid",
        ),
    )

    id = db.Column(db.Integer, primary_key=True)
    inspection_id = db.Column(db.ForeignKey("inspections.id"))
    task_id = db.Column(db.ForeignKey("maintenance_tasks.id"))
    kind = db.Column(db.String(20), nullable=False)
    file_path = db.Column(db.String(255), nullable=False, unique=True)
    mime_type = db.Column(db.String(50), nullable=False)
    size_bytes = db.Column(db.Integer, nullable=False)
    width = db.Column(db.Integer, nullable=False)
    height = db.Column(db.Integer, nullable=False)
    sha256 = db.Column(db.String(64), nullable=False)
    uploaded_by = user_fk()
    # Where the phone was when a repair photo was added (optional; see services/repair_check.py).
    latitude = db.Column(db.Numeric(9, 6))
    longitude = db.Column(db.Numeric(9, 6))
    gps_accuracy_m = db.Column(db.Numeric(8, 2))
    created_at = created_at_column()

    inspection = db.relationship("Inspection", back_populates="images")
    task = db.relationship("MaintenanceTask", back_populates="images")
