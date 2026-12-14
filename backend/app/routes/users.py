from flask_jwt_extended import current_user
from flask_smorest import Blueprint

from app.middleware.auth import roles_required
from app.routes.auth import SECURED
from app.schemas.auth import UserResponse
from app.schemas.user import (
    OfficerListResponse,
    UserCreateSchema,
    UserListResponse,
    UserQuery,
    UserUpdateSchema,
)
from app.services import users as user_service

users_bp = Blueprint("users", __name__, url_prefix="/api/users", description="Users")


@users_bp.route("", methods=["GET"])
@users_bp.doc(security=SECURED)
@users_bp.arguments(UserQuery, location="query")
@users_bp.response(200, UserListResponse)
@roles_required("admin")
def list_users(filters):
    """List users (administrator)"""
    items, meta = user_service.list_users(**filters)
    return {"data": items, "meta": meta}


@users_bp.route("", methods=["POST"])
@users_bp.doc(security=SECURED)
@users_bp.arguments(UserCreateSchema)
@users_bp.response(201, UserResponse)
@roles_required("admin")
def create_user(data):
    """Create an active account (administrator)"""
    return {"data": user_service.create_user(current_user, **data)}


@users_bp.route("/officers", methods=["GET"])
@users_bp.doc(security=SECURED)
@users_bp.response(200, OfficerListResponse)
@roles_required("engineer", "admin")
def list_officers():
    """Officers available for assignment"""
    return {"data": user_service.list_officers()}


@users_bp.route("/<int:user_id>", methods=["GET"])
@users_bp.doc(security=SECURED)
@users_bp.response(200, UserResponse)
@roles_required("admin")
def get_user(user_id):
    """View one user (administrator)"""
    return {"data": user_service.get_user(user_id)}


@users_bp.route("/<int:user_id>", methods=["PUT"])
@users_bp.doc(security=SECURED)
@users_bp.arguments(UserUpdateSchema)
@users_bp.response(200, UserResponse)
@roles_required("admin")
def update_user(data, user_id):
    """Approve, edit, change role or disable (administrator)"""
    return {"data": user_service.update_user(current_user, user_id, data)}


@users_bp.route("/<int:user_id>", methods=["DELETE"])
@users_bp.doc(security=SECURED)
@users_bp.response(200, UserResponse)
@roles_required("admin")
def delete_user(user_id):
    """Disable an account (administrator)"""
    return {"data": user_service.disable_user(current_user, user_id)}
