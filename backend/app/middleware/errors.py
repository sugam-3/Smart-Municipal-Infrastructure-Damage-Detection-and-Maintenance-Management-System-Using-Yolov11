from flask import jsonify
from werkzeug.exceptions import HTTPException


def register_error_handlers(app):
    """Return every HTTP error as JSON, never as an HTML page."""

    @app.errorhandler(HTTPException)
    def handle_http_error(error):
        body = {
            "code": error.name.lower().replace(" ", "_"),
            "message": error.description,
            "fields": {},
        }
        return jsonify(error=body), error.code