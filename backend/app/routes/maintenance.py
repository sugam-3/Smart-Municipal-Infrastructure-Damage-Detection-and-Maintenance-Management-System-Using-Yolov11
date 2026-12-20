from flask_jwt_extended import current_user
from flask_smorest import Blueprint

from app.middleware.auth import login_required, roles_required
from app.routes.auth import SECURED
from app.schemas.inspection import PhotoSchema
from app.schemas.maintenance import (
    RepairPhotoForm,
    StatusChangeSchema,
    TaskCreateSchema,
    TaskListResponse,
    TaskQuery,
    TaskResponse,
    TaskUpdateSchema,
)
from app.services import maintenance as task_service

maintenance_bp = Blueprint(
    "maintenance", __name__, url_prefix="/api/maintenance", description="Maintenance"
)


@maintenance_bp.route("", methods=["GET"])
@maintenance_bp.doc(security=SECURED)
@maintenance_bp.arguments(TaskQuery, location="query")
@maintenance_bp.response(200, TaskListResponse)
@login_required
def list_tasks(filters):
    """List tasks (officers see only their own)"""
    items, meta = task_service.list_tasks(current_user, **filters)
    return {"data": items, "meta": meta}


@maintenance_bp.route("", methods=["POST"])
@maintenance_bp.doc(security=SECURED)
@maintenance_bp.arguments(TaskCreateSchema)
@maintenance_bp.response(201, TaskResponse)
@roles_required("engineer")
def create_task(data):
    """Request maintenance for a reviewed inspection (engineer)"""
    return {"data": task_service.create_task(current_user, data)}


@maintenance_bp.route("/<int:task_id>", methods=["GET"])
@maintenance_bp.doc(security=SECURED)
@maintenance_bp.response(200, TaskResponse)
@login_required
def get_task(task_id):
    """View one task with its history and photos"""
    return {"data": task_service.get_task(current_user, task_id)}


@maintenance_bp.route("/<int:task_id>", methods=["PUT"])
@maintenance_bp.doc(security=SECURED)
@maintenance_bp.arguments(TaskUpdateSchema)
@maintenance_bp.response(200, TaskResponse)
@roles_required("engineer", "admin")
def update_task(data, task_id):
    """Assign an officer, set priority, due date or instructions"""
    return {"data": task_service.update_task(current_user, task_id, data)}


@maintenance_bp.route("/<int:task_id>/status", methods=["PATCH"])
@maintenance_bp.doc(security=SECURED)
@maintenance_bp.arguments(StatusChangeSchema)
@maintenance_bp.response(200, TaskResponse)
@login_required
def change_status(data, task_id):
    """Start, complete (officer) or cancel (engineer, administrator)"""
    return {"data": task_service.change_status(
        current_user, task_id, data["status"], data["note"], data["repair_remarks"])}


@maintenance_bp.route("/<int:task_id>/images", methods=["POST"])
@maintenance_bp.doc(security=SECURED)
@maintenance_bp.arguments(RepairPhotoForm, location="form")
@maintenance_bp.arguments(PhotoSchema, location="files")
@maintenance_bp.response(201, TaskResponse)
@login_required
def add_photo(form, files, task_id):
    """Add a photo of the finished repair, with the phone's location if it has one"""
    return {"data": task_service.add_photo(current_user, task_id, files["photo"], form)}


@maintenance_bp.route("/<int:task_id>/verify", methods=["POST"])
@maintenance_bp.doc(security=SECURED)
@maintenance_bp.response(200, TaskResponse)
@roles_required("engineer", "admin")
def verify_again(task_id):
    """Make the repair checks again on a completed task"""
    return {"data": task_service.verify_again(current_user, task_id)}
