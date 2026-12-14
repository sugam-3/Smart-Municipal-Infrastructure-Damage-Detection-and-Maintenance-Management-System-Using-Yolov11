"""Small helpers shared by the model files."""
from sqlalchemy import CheckConstraint

from app.extensions import db
from app.utils.time import utcnow


def one_of(column, values):
    """A database CHECK that a column only holds one of the listed values."""
    allowed = ", ".join(f"'{value}'" for value in values)
    return CheckConstraint(f"{column} IN ({allowed})", name=f"{column}_valid")


def created_at_column():
    return db.Column(db.DateTime, nullable=False, default=utcnow)


def updated_at_column():
    return db.Column(db.DateTime, nullable=False, default=utcnow, onupdate=utcnow)


def user_fk(nullable=False):
    """A column that records which user did something."""
    return db.Column(db.ForeignKey("users.id"), nullable=nullable)
