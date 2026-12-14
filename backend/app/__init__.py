from flask import Flask

from app import models  # noqa: F401  (registers the tables)
from app.config import Config
from app.extensions import db, migrate
from app.middleware.errors import register_error_handlers
from app.routes.health import health_bp
from app.seed import seed_command


def create_app(overrides=None):
    """Application factory: builds and returns a configured Flask app.

    `overrides` lets tests point the app at a separate test database.
    """
    app = Flask(__name__)
    app.config.from_object(Config())
    app.config.update(overrides or {})

    db.init_app(app)
    migrate.init_app(app, db)

    register_error_handlers(app)
    app.register_blueprint(health_bp)
    app.cli.add_command(seed_command)

    return app
