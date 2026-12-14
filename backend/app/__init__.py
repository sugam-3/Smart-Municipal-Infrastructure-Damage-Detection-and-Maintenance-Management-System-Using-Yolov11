from flask import Flask

from app import models  # noqa: F401  (registers the tables)
from app.config import Config
from app.extensions import db, migrate
from app.middleware.errors import register_error_handlers
from app.routes.health import health_bp


def create_app():
    """Application factory: builds and returns a configured Flask app."""
    app = Flask(__name__)
    app.config.from_object(Config())

    db.init_app(app)
    migrate.init_app(app, db)

    register_error_handlers(app)
    app.register_blueprint(health_bp)

    return app
