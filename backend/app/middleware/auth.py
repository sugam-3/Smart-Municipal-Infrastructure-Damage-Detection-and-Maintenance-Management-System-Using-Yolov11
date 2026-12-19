"""Login checks and role checks for protected routes."""
from functools import wraps

from flask import current_app, request
from flask_jwt_extended import current_user, verify_jwt_in_request

from app import constants as c
from app.extensions import db, jwt
from app.middleware.errors import error_response
from app.models import User
from app.utils.errors import ApiError


def roles_required(*roles):
    """Allow a route only for a logged-in user holding one of these roles."""

    def decorator(view):
        @wraps(view)
        def wrapper(*args, **kwargs):
            check_roles(roles)
            return view(*args, **kwargs)

        # Lets check_access() find the rule before the request body is parsed.
        wrapper.allowed_roles = roles
        return wrapper

    return decorator


def check_roles(roles):
    verify_jwt_in_request()
    # The role comes from the database, never from the request.
    if current_user.role not in roles:
        raise ApiError(403, "forbidden", "Your role cannot do this.")


def check_access():
    """Runs before every request. Without it, the request body would be validated
    first, and someone not allowed in would learn about the fields of the route."""
    view = current_app.view_functions.get(request.endpoint)
    roles = getattr(view, "allowed_roles", None)
    if roles is not None and request.method != "OPTIONS":
        check_roles(roles)


login_required = roles_required(*c.ROLES)


@jwt.user_lookup_loader
def load_user(header, payload):
    return db.session.get(User, int(payload["sub"]))


@jwt.token_in_blocklist_loader
def is_revoked(header, payload):
    """A token dies on logout, password change, or when the account is disabled."""
    user = db.session.get(User, int(payload["sub"]))
    return (
        user is None
        or user.account_status != "active"
        or payload.get("ver") != user.token_version
    )


@jwt.unauthorized_loader
def missing_token(reason):
    return error_response(401, "not_logged_in", "Log in to continue.")


@jwt.invalid_token_loader
def invalid_token(reason):
    return error_response(401, "invalid_token", "Your session is not valid. Log in again.")


@jwt.expired_token_loader
def expired_token(header, payload):
    return error_response(401, "token_expired", "Your session expired. Log in again.")


@jwt.revoked_token_loader
def revoked_token(header, payload):
    return error_response(401, "session_ended", "Your session ended. Log in again.")
