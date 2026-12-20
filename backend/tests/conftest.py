"""Test setup. Every test gets empty tables in the separate test database."""
import os

import pytest
from dotenv import load_dotenv
from sqlalchemy.engine import make_url

from app import create_app
from app.extensions import db

load_dotenv()


@pytest.fixture
def app(tmp_path):
    url = os.environ.get("TEST_DATABASE_URL")
    # Tables are dropped after each test, so refuse anything but a test database.
    if not url or not make_url(url).database.endswith("_test"):
        pytest.exit("Set TEST_DATABASE_URL to a database whose name ends in _test.")

    app = create_app(
        {
            "TESTING": True,
            "SQLALCHEMY_DATABASE_URI": url,
            "UPLOAD_FOLDER": str(tmp_path),
            # Outside services stay off in tests whatever backend/.env says.
            "OSM_CONTEXT_ENABLED": False,
            "LLM_DRAFT_ENABLED": False,
        }
    )
    with app.app_context():
        db.drop_all()
        db.create_all()
        yield app
        db.session.remove()
        db.drop_all()
