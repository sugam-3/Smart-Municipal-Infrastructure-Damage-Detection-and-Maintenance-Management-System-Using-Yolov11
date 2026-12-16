from flask_jwt_extended import current_user
from flask_smorest import Blueprint

from app.middleware.auth import roles_required
from app.routes.auth import SECURED
from app.schemas.dashboard import AdminResponse, EngineerResponse, MaintenanceResponse
from app.services import dashboard as dashboard_service

dashboard_bp = Blueprint(
    "dashboard", __name__, url_prefix="/api/dashboard", description="Dashboards"
)


@dashboard_bp.route("/engineer", methods=["GET"])
@dashboard_bp.doc(security=SECURED)
@dashboard_bp.response(200, EngineerResponse)
@roles_required("engineer", "admin")
def engineer():
    """Home figures: this month, review queue, recent inspections"""
    return {"data": dashboard_service.engineer(current_user)}


@dashboard_bp.route("/maintenance", methods=["GET"])
@dashboard_bp.doc(security=SECURED)
@dashboard_bp.response(200, MaintenanceResponse)
@roles_required("officer")
def maintenance():
    """The officer's own workload"""
    return {"data": dashboard_service.maintenance(current_user)}


@dashboard_bp.route("/admin", methods=["GET"])
@dashboard_bp.doc(security=SECURED)
@dashboard_bp.response(200, AdminResponse)
@roles_required("admin")
def admin():
    """System overview and analytics (administrator)"""
    return {"data": dashboard_service.admin()}
