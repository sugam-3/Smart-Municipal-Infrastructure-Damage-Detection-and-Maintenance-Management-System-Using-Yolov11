"""Business rules for accounts and sessions."""
from flask_jwt_extended import create_access_token
from sqlalchemy.exc import IntegrityError
from werkzeug.security import check_password_hash, generate_password_hash

from app.extensions import db
from app.models import User
from app.middleware import throttle
from app.services import audit
from app.utils.errors import ApiError

# Checked when the email is unknown, so both cases take about the same time.
_DUMMY_HASH = generate_password_hash("no-such-account")


def _email_taken():
    return ApiError(
        409,
        "email_taken",
        "An account with this email already exists.",
        {"email": ["Already registered."]},
    )


def register(full_name, email, password, phone=None):
    """Create a pending account with no role. An administrator approves it."""
    throttle.check_register()
    if User.query.filter_by(email=email).first():
        raise _email_taken()
    user = User(
        full_name=full_name,
        email=email,
        phone=phone,
        password_hash=generate_password_hash(password),
        account_status="pending",
    )
    db.session.add(user)
    try:
        db.session.flush()
    except IntegrityError:  # someone registered the same email a moment ago
        db.session.rollback()
        raise _email_taken()
    audit.record(user, "account_requested", "user", user.id)
    db.session.commit()
    return user


def issue_token(user):
    token = create_access_token(
        identity=str(user.id), additional_claims={"ver": user.token_version}
    )
    return {"access_token": token, "token_type": "Bearer", "user": user}


def login(email, password):
    throttle.check_login(email)
    user = User.query.filter_by(email=email).first()
    stored = user.password_hash if user else _DUMMY_HASH
    if not check_password_hash(stored, password) or user is None:
        throttle.login_failed(email)
        raise ApiError(401, "invalid_credentials", "Email or password is incorrect.")
    if user.account_status == "pending":
        raise ApiError(403, "account_pending", "Your account is awaiting approval.")
    if user.account_status != "active":
        raise ApiError(403, "account_disabled", "Your account is disabled.")
    throttle.login_succeeded(email)
    audit.record(user, "login", "user", user.id)
    db.session.commit()
    return issue_token(user)


def logout(user):
    user.token_version += 1
    audit.record(user, "logout", "user", user.id)
    db.session.commit()


def update_profile(user, full_name, phone=None):
    user.full_name = full_name
    user.phone = phone
    audit.record(user, "profile_updated", "user", user.id)
    db.session.commit()
    return user


def change_password(user, current_password, new_password):
    """Ends every existing session, then returns a fresh token for this one."""
    if not check_password_hash(user.password_hash, current_password):
        raise ApiError(
            422,
            "validation_failed",
            "Check the highlighted fields.",
            {"current_password": ["This password is not correct."]},
        )
    user.password_hash = generate_password_hash(new_password)
    user.token_version += 1
    audit.record(user, "password_changed", "user", user.id)
    db.session.commit()
    return issue_token(user)
