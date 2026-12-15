from flask_jwt_extended import current_user
from flask_smorest import Blueprint

from app.middleware.auth import login_required, roles_required
from app.routes.auth import SECURED
from app.schemas.detection import DetectionOneResponse, SeverityChangeInput
from app.services import detections as detection_service

detections_bp = Blueprint(
    "detections", __name__, url_prefix="/api/detections", description="Detections"
)


@detections_bp.route("/<int:detection_id>", methods=["GET"])
@detections_bp.doc(security=SECURED)
@detections_bp.response(200, DetectionOneResponse)
@login_required
def get_detection(detection_id):
    """One detection with its severity history"""
    return {"data": detection_service.get_detection(current_user, detection_id)}


@detections_bp.route("/<int:detection_id>/severity", methods=["PATCH"])
@detections_bp.doc(security=SECURED)
@detections_bp.arguments(SeverityChangeInput)
@detections_bp.response(200, DetectionOneResponse)
@roles_required("engineer")
def change_severity(data, detection_id):
    """Override the severity, with a reason (engineer)"""
    return {"data": detection_service.change_severity(
        current_user, detection_id, data["severity"], data["reason"])}
