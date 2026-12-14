from app.extensions import db
from app.models.base import created_at_column, user_fk


class Report(db.Model):
    """A saved snapshot of an inspection. A later review adds a new version."""

    __tablename__ = "reports"
    __table_args__ = (
        db.UniqueConstraint("inspection_id", "version"),
        db.UniqueConstraint("reference_code", "version"),
    )

    id = db.Column(db.Integer, primary_key=True)
    reference_code = db.Column(db.String(20), nullable=False)
    inspection_id = db.Column(db.ForeignKey("inspections.id"), nullable=False)
    version = db.Column(db.Integer, nullable=False, default=1)
    snapshot = db.Column(db.JSON, nullable=False)
    generated_by = user_fk()
    created_at = created_at_column()

    inspection = db.relationship("Inspection", back_populates="reports")
    generator = db.relationship("User")
