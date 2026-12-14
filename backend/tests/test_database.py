import pytest
from sqlalchemy.exc import DBAPIError

from app.extensions import db
from app.models import Image, Inspection, MaintenanceTask, User
from app.seed import seed_database


def rejected(record):
    """True if the database refuses to save the record."""
    db.session.add(record)
    with pytest.raises(DBAPIError):
        db.session.commit()
    db.session.rollback()
    return True


def make_user(**changes):
    values = {
        "full_name": "सीता राम",
        "email": "user@smartmunicipal.test",
        "password_hash": "not-a-real-hash",
        "role": "engineer",
        "account_status": "active",
    }
    return User(**{**values, **changes})


def test_nepali_text_is_stored_correctly(app):
    db.session.add(make_user())
    db.session.commit()
    db.session.expire_all()
    assert User.query.one().full_name == "सीता राम"


def test_email_must_be_unique(app):
    db.session.add(make_user())
    db.session.commit()
    assert rejected(make_user())


def test_active_user_needs_a_role(app):
    assert rejected(make_user(role=None))


def test_unknown_role_is_refused(app):
    assert rejected(make_user(role="mayor"))


def test_image_needs_an_owner(app):
    user = make_user()
    db.session.add(user)
    db.session.commit()
    orphan = Image(
        kind="inspection",
        file_path="orphan.png",
        mime_type="image/png",
        size_bytes=1,
        width=1,
        height=1,
        sha256="0" * 64,
        uploaded_by=user.id,
    )
    assert rejected(orphan)


def test_unknown_category_is_refused():
    with pytest.raises(ValueError):
        Inspection(category="tunnel")


def test_seed_builds_linked_records_once(app):
    assert seed_database("test-password") is True
    assert seed_database("test-password") is False

    assert User.query.count() == 5
    assert Inspection.query.count() == 6
    completed = MaintenanceTask.query.filter_by(status="completed").one()
    assert [h.to_status for h in completed.history] == [
        "pending",
        "assigned",
        "in_progress",
        "completed",
    ]
    assert completed.images[0].kind == "post_repair"
    assert completed.inspection.detection_runs[0].is_simulated


def test_passwords_are_hashed(app):
    seed_database("test-password")
    assert all("test-password" not in u.password_hash for u in User.query.all())
