from flask import Flask, request

from app import models  # noqa: F401  (registers the tables)
from app.config import Config
from app.extensions import api, db, jwt, migrate
from app.middleware.auth import check_access
from app.middleware.errors import register_error_handlers
from app.routes.audit import audit_bp
from app.routes.auth import auth_bp
from app.routes.dashboard import dashboard_bp
from app.routes.detections import detections_bp
from app.routes.health import health_bp
from app.routes.images import images_bp
from app.routes.inspections import inspections_bp
from app.routes.locations import locations_bp
from app.routes.maintenance import maintenance_bp
from app.routes.reports import reports_bp
from app.routes.users import users_bp
from app.seed import backfill_reports_command, reset_demo_command, seed_command


def create_app(overrides=None):
    """Application factory: builds and returns a configured Flask app.

    `overrides` lets tests point the app at a separate test database.
    """
    app = Flask(__name__)
    app.config.from_object(Config())
    app.config.update(overrides or {})

    if len(app.config["SECRET_KEY"]) < 32 and not app.config.get("TESTING"):
        app.logger.warning(
            "SECRET_KEY is short. Use a random value of 32+ characters: "
            'python -c "import secrets; print(secrets.token_hex(32))"'
        )

    db.init_app(app)
    migrate.init_app(app, db)
    jwt.init_app(app)
    api.init_app(app)

    # After api.init_app, so our error format replaces the library's.
    register_error_handlers(app)
    app.register_blueprint(health_bp)
    api.register_blueprint(auth_bp)
    api.register_blueprint(users_bp)
    api.register_blueprint(audit_bp)
    api.register_blueprint(inspections_bp)
    api.register_blueprint(images_bp)
    api.register_blueprint(detections_bp)
    api.register_blueprint(reports_bp)
    api.register_blueprint(maintenance_bp)
    api.register_blueprint(locations_bp)
    api.register_blueprint(dashboard_bp)
    @app.after_request
    def add_security_headers(response):
        response.headers.setdefault("X-Content-Type-Options", "nosniff")
        response.headers.setdefault("X-Frame-Options", "DENY")
        response.headers.setdefault("Referrer-Policy", "no-referrer")
        # Answers carry personal data and photos: keep them out of shared caches.
        if request.path.startswith("/api/") and not request.path.startswith("/api/docs"):
            response.headers.setdefault("Cache-Control", "no-store")
        return response

    app.before_request(check_access)
    app.cli.add_command(seed_command)
    app.cli.add_command(reset_demo_command)
    app.cli.add_command(backfill_reports_command)

    return app
