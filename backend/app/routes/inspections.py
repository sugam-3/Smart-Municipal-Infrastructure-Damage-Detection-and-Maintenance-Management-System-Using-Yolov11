from flask_jwt_extended import current_user
from flask_smorest import Blueprint

from app.middleware.auth import login_required, roles_required
from app.routes.auth import SECURED
from app.schemas.common import MessageResponse
from app.schemas.detection import DetectionResponse
from app.schemas.inspection import (
    CalibrationInput,
    InspectionCreateSchema,
    InspectionListResponse,
    InspectionQuery,
    InspectionResponse,
    InspectionUpdateSchema,
    NearbyQuery,
    NearbyResponse,
    PhotoSchema,
    ReviewSchema,
    SummaryDraftResponse,
    SummaryInput,
)
from app.services import detection as detection_service
from app.services import duplicates as duplicate_service
from app.services import inspections as inspection_service

inspections_bp = Blueprint(
    "inspections", __name__, url_prefix="/api/inspections", description="Inspections"
)


@inspections_bp.route("", methods=["GET"])
@inspections_bp.doc(security=SECURED)
@inspections_bp.arguments(InspectionQuery, location="query")
@inspections_bp.response(200, InspectionListResponse)
@roles_required("engineer", "admin")
def list_inspections(filters):
    """List inspections, newest first"""
    items, meta = inspection_service.list_inspections(current_user, **filters)
    return {"data": items, "meta": meta}


@inspections_bp.route("/nearby", methods=["GET"])
@inspections_bp.doc(security=SECURED)
@inspections_bp.arguments(NearbyQuery, location="query")
@inspections_bp.response(200, NearbyResponse)
@roles_required("engineer", "admin")
def nearby_inspections(filters):
    """Inspections already recorded within the duplicate radius of a point"""
    return {"data": duplicate_service.nearby(**filters)}


@inspections_bp.route("", methods=["POST"])
@inspections_bp.doc(security=SECURED)
@inspections_bp.arguments(InspectionCreateSchema, location="form")
@inspections_bp.arguments(PhotoSchema, location="files")
@inspections_bp.response(201, InspectionResponse)
@roles_required("engineer")
def create_inspection(data, files):
    """Record a new inspection with its photo (engineer)"""
    inspection, created = inspection_service.create_inspection(
        current_user, data, files["photo"]
    )
    return {"data": inspection}, 201 if created else 200


@inspections_bp.route("/<int:inspection_id>", methods=["GET"])
@inspections_bp.doc(security=SECURED)
@inspections_bp.response(200, InspectionResponse)
@login_required
def get_inspection(inspection_id):
    """View one inspection (officers: only for their tasks)"""
    return {"data": inspection_service.get_inspection(current_user, inspection_id)}


@inspections_bp.route("/<int:inspection_id>", methods=["PUT"])
@inspections_bp.doc(security=SECURED)
@inspections_bp.arguments(InspectionUpdateSchema)
@inspections_bp.response(200, InspectionResponse)
@roles_required("engineer", "admin")
def update_inspection(data, inspection_id):
    """Edit before review (owner or administrator)"""
    return {"data": inspection_service.update_inspection(current_user, inspection_id, data)}


@inspections_bp.route("/<int:inspection_id>", methods=["DELETE"])
@inspections_bp.doc(security=SECURED)
@inspections_bp.response(200, MessageResponse)
@roles_required("engineer", "admin")
def delete_inspection(inspection_id):
    """Remove an inspection (owner or administrator)"""
    inspection_service.delete_inspection(current_user, inspection_id)
    return {"data": {"message": "Inspection deleted."}}


@inspections_bp.route("/<int:inspection_id>/calibration", methods=["PUT"])
@inspections_bp.doc(security=SECURED)
@inspections_bp.arguments(CalibrationInput)
@inspections_bp.response(200, InspectionResponse)
@roles_required("engineer", "admin")
def set_calibration(data, inspection_id):
    """Set the scale: two marks on the photo a known real distance apart"""
    return {"data": inspection_service.set_scale(current_user, inspection_id, **data)}


@inspections_bp.route("/<int:inspection_id>/calibration", methods=["DELETE"])
@inspections_bp.doc(security=SECURED)
@inspections_bp.response(200, InspectionResponse)
@roles_required("engineer", "admin")
def clear_calibration(inspection_id):
    """Remove the scale, so sizes are no longer given"""
    return {"data": inspection_service.clear_scale(current_user, inspection_id)}


@inspections_bp.route("/<int:inspection_id>/context", methods=["POST"])
@inspections_bp.doc(security=SECURED)
@inspections_bp.response(200, InspectionResponse)
@roles_required("engineer", "admin")
def fetch_context(inspection_id):
    """Look up roads and schools or hospitals nearby (OpenStreetMap) for the priority score"""
    return {"data": inspection_service.fetch_context(current_user, inspection_id)}


@inspections_bp.route("/<int:inspection_id>/summary/draft", methods=["POST"])
@inspections_bp.doc(security=SECURED)
@inspections_bp.response(200, SummaryDraftResponse)
@roles_required("engineer", "admin")
def draft_summary(inspection_id):
    """A draft summary to edit (plain template, or Gemini when switched on). Nothing is saved"""
    return {"data": inspection_service.draft_summary(current_user, inspection_id)}


@inspections_bp.route("/<int:inspection_id>/summary", methods=["PUT"])
@inspections_bp.doc(security=SECURED)
@inspections_bp.arguments(SummaryInput)
@inspections_bp.response(200, InspectionResponse)
@roles_required("engineer", "admin")
def save_summary(data, inspection_id):
    """Save the engineer's summary"""
    return {"data": inspection_service.save_summary(current_user, inspection_id, **data)}


@inspections_bp.route("/<int:inspection_id>/review", methods=["PATCH"])
@inspections_bp.doc(security=SECURED)
@inspections_bp.arguments(ReviewSchema)
@inspections_bp.response(200, InspectionResponse)
@roles_required("engineer")
def review_inspection(data, inspection_id):
    """Decide whether repair is needed (engineer)"""
    return {"data": inspection_service.review_inspection(current_user, inspection_id, **data)}


@inspections_bp.route("/<int:inspection_id>/detect", methods=["POST"])
@inspections_bp.doc(security=SECURED)
@inspections_bp.response(200, DetectionResponse)
@roles_required("engineer", "admin")
def detect(inspection_id):
    """Run damage detection again after a failure (owner or administrator)"""
    inspection = inspection_service.load_for_detection(current_user, inspection_id)
    detection_service.run_detection(current_user, inspection)
    return {"data": detection_service.contract(inspection)}


@inspections_bp.route("/<int:inspection_id>/detections", methods=["GET"])
@inspections_bp.doc(security=SECURED)
@inspections_bp.response(200, DetectionResponse)
@login_required
def list_detections(inspection_id):
    """Latest detection result (officers: only for their tasks)"""
    inspection = inspection_service.load_for_reading(current_user, inspection_id)
    return {"data": detection_service.contract(inspection)}
