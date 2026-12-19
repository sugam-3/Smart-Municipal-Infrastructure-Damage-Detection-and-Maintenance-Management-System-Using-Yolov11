from flask import jsonify
from werkzeug.exceptions import HTTPException

from app.utils.errors import ApiError


def error_response(status, code, message, fields=None):
    body = {"code": code, "message": message, "fields": fields or {}}
    return jsonify(error=body), status


def register_error_handlers(app):
    """Return every error as JSON in one shape."""

    @app.errorhandler(ApiError)
    def handle_api_error(error):
        response, status = error_response(error.status, error.code, error.message, error.fields)
        if getattr(error, "retry_after", None):
            response.headers["Retry-After"] = str(error.retry_after)
        return response, status

    @app.errorhandler(HTTPException)
    def handle_http_error(error):
        # Request validation errors arrive as {"json": {field: [messages]}}.
        messages = getattr(error, "data", {}).get("messages", {})
        fields = {}
        if isinstance(messages, dict):
            for location in messages.values():
                if isinstance(location, dict):  # a plain string means a malformed body
                    fields.update(location)
        if fields:
            return error_response(
                error.code, "validation_failed", "Check the highlighted fields.", fields
            )
        code = error.name.lower().replace(" ", "_")
        return error_response(error.code, code, error.description)
