from app.extensions import db
from app.models.base import created_at_column, user_fk


class AuditLog(db.Model):
    """Who did what. Shown to the administrator."""

    __tablename__ = "audit_logs"
    __table_args__ = (db.Index(None, "created_at"),)

    id = db.Column(db.Integer, primary_key=True)
    actor_id = user_fk(nullable=True)
    action = db.Column(db.String(60), nullable=False)
    entity_type = db.Column(db.String(40), nullable=False)
    entity_id = db.Column(db.Integer)
    details = db.Column(db.JSON)
    created_at = created_at_column()

    actor = db.relationship("User")
