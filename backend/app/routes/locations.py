from flask_jwt_extended import current_user
from flask_smorest import Blueprint

from app.middleware.auth import login_required
from app.routes.auth import SECURED
from app.schemas.location import LocationQuery, LocationResponse
from app.services import locations as location_service

locations_bp = Blueprint("locations", __name__, url_prefix="/api/locations", description="Map")


@locations_bp.route("", methods=["GET"])
@locations_bp.doc(security=SECURED)
@locations_bp.arguments(LocationQuery, location="query")
@locations_bp.response(200, LocationResponse)
@login_required
def list_locations(filters):
    """Map markers for inspections (officers: only their tasks)"""
    markers, meta = location_service.list_markers(current_user, **filters)
    return {"data": markers, "meta": meta}
