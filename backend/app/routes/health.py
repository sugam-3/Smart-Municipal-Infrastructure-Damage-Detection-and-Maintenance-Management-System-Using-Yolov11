from flask import Blueprint, current_app, jsonify
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError

from app.extensions import db

health_bp = Blueprint("health", __name__, url_prefix="/api")


@health_bp.get("/health")
def health():
    """Reports whether the API is running and can reach the database."""
    try:
        db.session.execute(text("SELECT 1"))
    except SQLAlchemyError:
        current_app.logger.exception("Database check failed")
        error = {
            "code": "database_unavailable",
            "message": "The API cannot reach the database.",
            "fields": {},
        }
        return jsonify(error=error), 503

    return jsonify(
        data={"status": "ok", "service": "smart-municipal-api", "database": "ok"}
    )