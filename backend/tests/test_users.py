import pytest
from werkzeug.security import generate_password_hash

from app.extensions import db
from app.models import Inspection, MaintenanceTask, User

PASSWORD = "correct-horse-1"


@pytest.fixture
def client(app):
    return app.test_client()


def add_user(role="engineer", email=None, status="active"):
    email = email or f"{role}@smartmunicipal.test"
    user = User(
        full_name=email.split("@")[0],
        email=email,
        password_hash=generate_password_hash(PASSWORD),
        role=role,
        account_status=status,
    )
    db.session.add(user)
    db.session.commit()
    return user


def sign_in(client, user, password=PASSWORD):
    body = {"email": user.email, "password": password}
    token = client.post("/api/auth/login", json=body).get_json()["data"]["access_token"]
    return {"Authorization": f"Bearer {token}"}


@pytest.fixture
def admin(client):
    user = add_user("admin")
    return user, sign_in(client, user)


@pytest.mark.parametrize("role", ["engineer", "officer"])
def test_only_admin_can_manage_users(client, role):
    user = add_user(role)
    headers = sign_in(client, user)
    assert client.get("/api/users", headers=headers).status_code == 403
    assert client.get("/api/audit-logs", headers=headers).status_code == 403
    response = client.put(f"/api/users/{user.id}", json={"role": "admin"}, headers=headers)
    assert response.status_code == 403
    assert client.get("/api/users").status_code == 401


def test_admin_approves_a_pending_account(client, admin):
    _, headers = admin
    applicant = add_user(None, "new@example.com", "pending")

    listed = client.get("/api/users", headers=headers).get_json()
    assert listed["data"][0]["email"] == "new@example.com"  # pending first
    assert listed["meta"]["total"] == 2

    no_role = client.put(
        f"/api/users/{applicant.id}", json={"account_status": "active"}, headers=headers
    )
    assert no_role.status_code == 422

    body = {"role": "officer", "account_status": "active"}
    approved = client.put(f"/api/users/{applicant.id}", json=body, headers=headers)
    assert approved.get_json()["data"]["role"] == "officer"
    assert sign_in(client, applicant)


def test_admin_creates_searches_and_filters(client, admin):
    _, headers = admin
    body = {"full_name": "Hari Thapa", "email": "hari@example.com",
            "password": PASSWORD, "role": "engineer"}
    assert client.post("/api/users", json=body, headers=headers).status_code == 201
    assert client.post("/api/users", json=body, headers=headers).status_code == 409
    found = client.get("/api/users?q=hari&role=engineer", headers=headers).get_json()
    assert [u["email"] for u in found["data"]] == ["hari@example.com"]
    assert client.get("/api/users?q=%25", headers=headers).get_json()["data"] == []


def test_role_change_ends_the_old_session(client, admin):
    _, headers = admin
    engineer = add_user("engineer")
    old = sign_in(client, engineer)
    client.put(f"/api/users/{engineer.id}", json={"role": "officer"}, headers=headers)
    assert client.get("/api/auth/me", headers=old).status_code == 401


def test_admin_cannot_lock_themselves_out(client, admin):
    me, headers = admin
    assert client.delete(f"/api/users/{me.id}", headers=headers).status_code == 409
    response = client.put(f"/api/users/{me.id}", json={"role": "engineer"}, headers=headers)
    assert response.status_code == 409


def test_delete_disables_but_keeps_the_record(client, admin):
    _, headers = admin
    engineer = add_user("engineer")
    response = client.delete(f"/api/users/{engineer.id}", headers=headers)
    assert response.get_json()["data"]["account_status"] == "disabled"
    assert db.session.get(User, engineer.id) is not None
    log = client.get("/api/audit-logs", headers=headers).get_json()["data"]
    assert log[0]["action"] == "user_updated"


def test_officer_with_open_work_cannot_be_disabled(client, admin):
    _, headers = admin
    engineer, officer = add_user("engineer"), add_user("officer")
    inspection = Inspection(
        reference_code="INS-T-1", engineer=engineer, category="road",
        latitude=27.7, longitude=85.3, location_source="gps",
    )
    task = MaintenanceTask(
        reference_code="MT-T-1", inspection=inspection, created_by=engineer.id,
        assigned_to=officer.id, status="assigned",
    )
    db.session.add_all([inspection, task])
    db.session.commit()

    assert client.delete(f"/api/users/{officer.id}", headers=headers).status_code == 409
    officers = client.get("/api/users/officers", headers=sign_in(client, engineer))
    assert officers.get_json()["data"][0]["open_tasks"] == 1


def test_validation(client, admin):
    me, headers = admin
    assert client.put(f"/api/users/{me.id}", json={}, headers=headers).status_code == 422
    assert client.get("/api/users/999", headers=headers).status_code == 404
    assert client.get("/api/users?per_page=1000", headers=headers).status_code == 422
