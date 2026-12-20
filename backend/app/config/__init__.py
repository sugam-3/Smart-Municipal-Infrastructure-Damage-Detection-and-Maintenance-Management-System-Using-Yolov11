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

        # Two inspections of one category closer than this are flagged as possible duplicates.
        self.DUPLICATE_RADIUS_M = 15
        # A repair photo must be taken this close to the damage (draft value, see docs/PHASE8_PLAN.md).
        self.REPAIR_RADIUS_M = 50

        # "mock" makes up results. "yolo" runs the trained model in YOLO_MODEL_PATH (see
        # docs/AI_INTEGRATION.md); it is refused until that file exists.
        self.DETECTION_PROVIDER = os.environ.get("DETECTION_PROVIDER", "mock")
        if self.DETECTION_PROVIDER not in ("mock", "yolo"):
            raise RuntimeError("DETECTION_PROVIDER must be mock or yolo.")
        self.YOLO_MODEL_PATH = os.environ.get("YOLO_MODEL_PATH", "")
        self.YOLO_CONFIDENCE = float(os.environ.get("YOLO_CONFIDENCE", "0.25"))
        if not 0 < self.YOLO_CONFIDENCE < 1:
            raise RuntimeError("YOLO_CONFIDENCE must be between 0 and 1.")
        if self.DETECTION_PROVIDER == "yolo" and not os.path.isfile(self.YOLO_MODEL_PATH):
            raise RuntimeError(
                "DETECTION_PROVIDER=yolo needs YOLO_MODEL_PATH to point to a trained .pt file. "
                "Until a model exists, use DETECTION_PROVIDER=mock."
            )
        # normal, no_damage or failed: lets the app's empty and error screens be tested.
        self.MOCK_DETECTION_MODE = os.environ.get("MOCK_DETECTION_MODE", "normal")
        if self.MOCK_DETECTION_MODE not in ("normal", "no_damage", "failed"):
            raise RuntimeError("MOCK_DETECTION_MODE must be normal, no_damage or failed.")

        # Surroundings from OpenStreetMap (Overpass). Off until switched on in .env, because it
        # sends the damage's coordinates to a public outside service.
        self.OSM_CONTEXT_ENABLED = os.environ.get("OSM_CONTEXT_ENABLED", "false").lower() == "true"
        self.OVERPASS_URL = os.environ.get("OVERPASS_URL", "https://overpass-api.de/api/interpreter")
        self.OVERPASS_TIMEOUT_S = 10

        # Optional wording help from Gemini. The summary feature works without it (a plain
        # template is used). The key is read from the environment only and is never sent to
        # the app. Needs GEMINI_API_KEY and GEMINI_MODEL (copy a model name from Google AI Studio).
        self.GEMINI_API_KEY = os.environ.get("GEMINI_API_KEY", "")
        self.GEMINI_MODEL = os.environ.get("GEMINI_MODEL", "")
        self.GEMINI_URL = os.environ.get(
            "GEMINI_URL", "https://generativelanguage.googleapis.com/v1beta/models")
        self.GEMINI_TIMEOUT_S = 20
        self.LLM_DRAFT_ENABLED = (
            os.environ.get("LLM_DRAFT_ENABLED", "false").lower() == "true"
            and bool(self.GEMINI_API_KEY) and bool(self.GEMINI_MODEL)
        )

        # Repeated wrong passwords are slowed down (see middleware/throttle.py).
        self.LOGIN_MAX_FAILURES = 5  # per email and address
        self.LOGIN_MAX_FAILURES_PER_IP = 30  # per address, across emails
        self.LOGIN_WINDOW_SECONDS = 15 * 60
        self.REGISTER_MAX = 10  # account requests per address
        self.REGISTER_WINDOW_SECONDS = 60 * 60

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
