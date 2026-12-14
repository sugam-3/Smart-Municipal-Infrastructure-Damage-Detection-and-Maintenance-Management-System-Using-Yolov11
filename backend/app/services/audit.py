from app.extensions import db
from app.models import AuditLog


def record(actor, action, entity_type, entity_id=None, details=None):
    """Add an audit entry. The caller commits it together with the change."""
    db.session.add(
        AuditLog(
            actor_id=actor.id if actor else None,
            action=action,
            entity_type=entity_type,
            entity_id=entity_id,
            details=details,
        )
    )
