"""Account administration rules."""
from sqlalchemy import func, or_, select
from sqlalchemy.exc import IntegrityError
from werkzeug.security import generate_password_hash

from app.extensions import db
from app.models import MaintenanceTask, User
from app.services import audit
from app.utils.errors import ApiError
from app.utils.pagination import paginate

OPEN_TASKS = ("assigned", "in_progress")


def _email_taken():
    return ApiError(
        409,
        "email_taken",
        "An account with this email already exists.",
        {"email": ["Already registered."]},
    )


def _save():
    try:
        db.session.commit()
    except IntegrityError:
        db.session.rollback()
        raise _email_taken()


def list_users(page, per_page, role=None, account_status=None, q=None):
    query = select(User)
    if role:
        query = query.where(User.role == role)
    if account_status:
        query = query.where(User.account_status == account_status)
    if q:
        query = query.where(
            or_(
                User.full_name.contains(q, autoescape=True),
                User.email.contains(q, autoescape=True),
            )
        )
    # Accounts waiting for approval come first.
    query = query.order_by(User.account_status != "pending", User.full_name, User.id)
    return paginate(query, page, per_page)


def get_user(user_id):
    user = db.session.get(User, user_id)
    if user is None:
        raise ApiError(404, "user_not_found", "That user does not exist.")
    return user


def create_user(actor, full_name, email, password, role, phone=None):
    if User.query.filter_by(email=email).first():
        raise _email_taken()
    user = User(
        full_name=full_name,
        email=email,
        phone=phone,
        role=role,
        account_status="active",
        password_hash=generate_password_hash(password),
    )
    db.session.add(user)
    try:
        db.session.flush()
    except IntegrityError:
        db.session.rollback()
        raise _email_taken()
    audit.record(actor, "user_created", "user", user.id, {"role": role})
    _save()
    return user


def _open_task_count(user_id):
    query = select(func.count(MaintenanceTask.id)).where(
        MaintenanceTask.assigned_to == user_id,
        MaintenanceTask.status.in_(OPEN_TASKS),
    )
    return db.session.scalar(query)


def update_user(actor, user_id, changes):
    user = get_user(user_id)
    role = changes.get("role", user.role)
    status = changes.get("account_status", user.account_status)
    role_changed = role != user.role
    status_changed = status != user.account_status
    disabling = status_changed and status == "disabled"

    # Stops an administrator locking themselves (and possibly everyone) out.
    if user.id == actor.id and (role_changed or disabling):
        raise ApiError(409, "own_account", "You cannot change your own role or disable yourself.")
    if status == "active" and role is None:
        raise ApiError(
            422,
            "validation_failed",
            "Choose a role before approving this account.",
            {"role": ["Required to activate an account."]},
        )
    if (role_changed or disabling) and _open_task_count(user.id):
        raise ApiError(409, "has_open_tasks", "Reassign this officer's open tasks first.")

    email = changes.get("email")
    if email and email != user.email and User.query.filter_by(email=email).first():
        raise _email_taken()

    changed = []
    for name in ("full_name", "email", "phone", "role", "account_status"):
        if name in changes and changes[name] != getattr(user, name):
            setattr(user, name, changes[name])
            changed.append(name)
    if "password" in changes:
        user.password_hash = generate_password_hash(changes["password"])
        changed.append("password")

    # A new role, status or password ends the person's current sessions.
    if role_changed or status_changed or "password" in changes:
        user.token_version += 1

    if changed:
        audit.record(
            actor,
            "user_updated",
            "user",
            user.id,
            {"changed": changed, "role": user.role, "account_status": user.account_status},
        )
        _save()
    return user


def disable_user(actor, user_id):
    """Accounts are never removed, so past inspections keep their author."""
    return update_user(actor, user_id, {"account_status": "disabled"})


def list_officers():
    """Active officers and how busy each one is, for assigning work."""
    open_tasks = func.count(MaintenanceTask.id).label("open_tasks")
    query = (
        select(User.id, User.full_name, User.phone, open_tasks)
        .outerjoin(
            MaintenanceTask,
            (MaintenanceTask.assigned_to == User.id)
            & MaintenanceTask.status.in_(OPEN_TASKS),
        )
        .where(User.role == "officer", User.account_status == "active")
        .group_by(User.id, User.full_name, User.phone)
        .order_by(open_tasks, User.full_name)
    )
    return db.session.execute(query).mappings().all()
