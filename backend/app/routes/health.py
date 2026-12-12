from flask import Blueprint, jsonify

health_bp = Blueprint("health", __name__, url_prefix="/api")


@health_bp.get("/health")
def health():
    """Lets us, and later the mobile app, check that the API is reachable."""
    return jsonify(data={"status": "ok", "service": "smart-municipal-api"})