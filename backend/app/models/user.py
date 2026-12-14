from app import constants as c
from app.extensions import db
from app.models.base import created_at_column, one_of, updated_at_column


class User(db.Model):
    __tablename__ = "users"
    __table_args__ = (
        one_of("role", c.ROLES),
        one_of("account_status", c.ACCOUNT_STATUSES),
        # A pending account may have no role yet; an active one must have it.
        db.CheckConstraint(
            "account_status <> 'active' OR role IS NOT NULL",
            name="active_has_role",
        ),
    )

    id = db.Column(db.Integer, primary_key=True)
    full_name = db.Column(db.String(120), nullable=False)
    email = db.Column(db.String(255), nullable=False, unique=True)
    phone = db.Column(db.String(20))
    password_hash = db.Column(db.String(255), nullable=False)
    role = db.Column(db.String(20))
    account_status = db.Column(db.String(20), nullable=False, default="pending")
    # Raising this number makes every token issued earlier invalid (logout).
    token_version = db.Column(db.Integer, nullable=False, default=0)
    created_at = created_at_column()
    updated_at = updated_at_column()
