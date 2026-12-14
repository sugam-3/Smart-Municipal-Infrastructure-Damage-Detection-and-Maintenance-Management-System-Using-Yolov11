"""HTTP layer only: validate the request, call a service, shape the reply."""
from flask_jwt_extended import current_user
from flask_smorest import Blueprint

from app.middleware.auth import login_required
from app.schemas.auth import (
    LoginSchema,
    PasswordChangeSchema,
    ProfileSchema,
    RegisterSchema,
    TokenResponse,
    UserResponse,
)
from app.schemas.common import MessageResponse
from app.services import auth as auth_service

auth_bp = Blueprint("auth", __name__, url_prefix="/api/auth", description="Accounts")

# Marks a route as needing a token in the API documentation.
SECURED = [{"bearerAuth": []}]


@auth_bp.route("/register", methods=["POST"])
@auth_bp.arguments(RegisterSchema)
@auth_bp.response(201, UserResponse)
def register(data):
    """Request an account"""
    return {"data": auth_service.register(**data)}


@auth_bp.route("/login", methods=["POST"])
@auth_bp.arguments(LoginSchema)
@auth_bp.response(200, TokenResponse)
def login(data):
    """Log in and receive an access token"""
    return {"data": auth_service.login(**data)}


@auth_bp.route("/logout", methods=["POST"])
@auth_bp.doc(security=SECURED)
@auth_bp.response(200, MessageResponse)
@login_required
def logout():
    """End all of your sessions"""
    auth_service.logout(current_user)
    return {"data": {"message": "Logged out."}}


@auth_bp.route("/me", methods=["GET"])
@auth_bp.doc(security=SECURED)
@auth_bp.response(200, UserResponse)
@login_required
def me():
    """Your profile"""
    return {"data": current_user}


@auth_bp.route("/me", methods=["PUT"])
@auth_bp.doc(security=SECURED)
@auth_bp.arguments(ProfileSchema)
@auth_bp.response(200, UserResponse)
@login_required
def update_me(data):
    """Update your name and phone"""
    return {"data": auth_service.update_profile(current_user, **data)}


@auth_bp.route("/password", methods=["PUT"])
@auth_bp.doc(security=SECURED)
@auth_bp.arguments(PasswordChangeSchema)
@auth_bp.response(200, TokenResponse)
@login_required
def change_password(data):
    """Change your password"""
    return {"data": auth_service.change_password(current_user, **data)}
