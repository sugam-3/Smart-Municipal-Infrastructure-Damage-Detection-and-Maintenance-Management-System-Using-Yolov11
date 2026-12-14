import os
from datetime import timedelta
from pathlib import Path

BACKEND_DIR = Path(__file__).resolve().parents[2]


def _required(name):
    value = os.environ.get(name)
    if not value:
        raise RuntimeError(f"{name} is missing. Add it to backend/.env.")
    return value


class Config:
    """Settings read from environment variables (loaded from .env)."""

    def __init__(self):
        self.SECRET_KEY = _required("SECRET_KEY")
        self.SQLALCHEMY_DATABASE_URI = _required("DATABASE_URL")
        # Replace connections that MySQL closed while the app was idle.
        self.SQLALCHEMY_ENGINE_OPTIONS = {"pool_pre_ping": True}
        # Photos live on disk; the database stores only their relative paths.
        self.UPLOAD_FOLDER = str(BACKEND_DIR / "uploads")
        self.MAX_PHOTO_BYTES = 10 * 1024 * 1024
        # Flask refuses a larger request early; the extra room is for the form fields.
        self.MAX_CONTENT_LENGTH = self.MAX_PHOTO_BYTES + 1024 * 1024

        self.JWT_SECRET_KEY = self.SECRET_KEY
        # One working day; logout ends a session sooner.
        self.JWT_ACCESS_TOKEN_EXPIRES = timedelta(hours=8)

        # API documentation at /api/docs/swagger
        self.API_TITLE = "Smart Municipal API"
        self.API_VERSION = "1.0"
        self.OPENAPI_VERSION = "3.0.3"
        self.OPENAPI_URL_PREFIX = "/api/docs"
        self.OPENAPI_SWAGGER_UI_PATH = "/swagger"
        self.OPENAPI_SWAGGER_UI_URL = "https://cdn.jsdelivr.net/npm/swagger-ui-dist/"
        self.API_SPEC_OPTIONS = {
            "components": {
                "securitySchemes": {
                    "bearerAuth": {"type": "http", "scheme": "bearer"}
                }
            }
        }
