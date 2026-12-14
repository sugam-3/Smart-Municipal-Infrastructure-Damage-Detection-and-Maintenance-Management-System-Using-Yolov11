from flask import current_app, send_from_directory
from flask_jwt_extended import current_user
from flask_smorest import Blueprint

from app.middleware.auth import login_required
from app.routes.auth import SECURED
from app.services import images as image_service

images_bp = Blueprint("images", __name__, url_prefix="/api/images", description="Photos")


@images_bp.route("/<int:image_id>", methods=["GET"])
@images_bp.doc(security=SECURED)
@login_required
def get_image(image_id):
    """Download a photo"""
    image = image_service.get_image(current_user, image_id)
    response = send_from_directory(
        current_app.config["UPLOAD_FOLDER"], image.file_path, mimetype=image.mime_type
    )
    # Shared caches must not keep a copy of a protected photo.
    response.cache_control.private = True
    response.cache_control.public = False
    response.headers["X-Content-Type-Options"] = "nosniff"
    return response
