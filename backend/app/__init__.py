from flask import Flask

from app.config import Config
from app.extensions import db
from app.middleware.errors import register_error_handlers
from app.routes.health import health_bp


def create_app():
    """Application factory: builds and returns a configured Flask app."""
    app = Flask(__name__)
    app.config.from_object(Config())

    db.init_app(app)

    register_error_handlers(app)
    app.register_blueprint(health_bp)

    return app