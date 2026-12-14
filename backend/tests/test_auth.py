import pytest
from werkzeug.security import generate_password_hash

from app.extensions import db
from app.middleware.auth import roles_required
from app.models import User

EMAIL = "engineer@smartmunicipal.test"
PASSWORD = "correct-horse-1"


@pytest.fixture
def client(app):
    return app.test_client()


def add_user(status="active", role="engineer", email=EMAIL):
    user = User(
        full_name="Test User",
        email=email,
        password_hash=generate_password_hash(PASSWORD),
        role=role,
        account_status=status,
    )
    db.session.add(user)
    db.session.commit()
    return user


def login(client, password=PASSWORD, email=EMAIL):
    return client.post("/api/auth/login", json={"email": email, "password": password})


def bearer(response):
    return {"Authorization": f"Bearer {response.get_json()['data']['access_token']}"}


def test_register_creates_pending_account_without_role(client):
    body = {"full_name": "New Person", "email": " New@Example.com ", "password": PASSWORD}
    response = client.post("/api/auth/register", json=body)
    data = response.get_json()["data"]
    assert response.status_code == 201
    assert data["email"] == "new@example.com"
    assert data["role"] is None and data["account_status"] == "pending"
    assert "password_hash" not in data
    assert client.post("/api/auth/register", json=body).status_code == 409


def test_register_cannot_choose_a_role(client):
    body = {"full_name": "Intruder", "email": "x@example.com", "password": PASSWORD, "role": "admin"}
    response = client.post("/api/auth/register", json=body)
    assert response.status_code == 422
    assert "role" in response.get_json()["error"]["fields"]


def test_login_and_read_profile(client):
    add_user()
    response = login(client)
    assert response.status_code == 200
    me = client.get("/api/auth/me", headers=bearer(response))
    assert me.get_json()["data"]["email"] == EMAIL


def test_wrong_password_and_unknown_email_look_the_same(client):
    add_user()
    wrong = login(client, password="wrong-password")
    unknown = login(client, email="nobody@example.com")
    assert wrong.status_code == unknown.status_code == 401
    assert wrong.get_json() == unknown.get_json()


@pytest.mark.parametrize("status,code", [("pending", "account_pending"), ("disabled", "account_disabled")])
def test_inactive_accounts_cannot_log_in(client, status, code):
    add_user(status=status)
    response = login(client)
    assert response.status_code == 403
    assert response.get_json()["error"]["code"] == code


def test_protected_route_needs_a_valid_token(client):
    assert client.get("/api/auth/me").status_code == 401
    bad = client.get("/api/auth/me", headers={"Authorization": "Bearer nonsense"})
    assert bad.status_code == 401


def test_logout_ends_the_session(client):
    add_user()
    headers = bearer(login(client))
    assert client.post("/api/auth/logout", headers=headers).status_code == 200
    assert client.get("/api/auth/me", headers=headers).status_code == 401


def test_disabling_an_account_ends_its_session(client):
    user = add_user()
    headers = bearer(login(client))
    user.account_status = "disabled"
    db.session.commit()
    assert client.get("/api/auth/me", headers=headers).status_code == 401


def test_password_change(client):
    add_user()
    old = bearer(login(client))
    body = {"current_password": PASSWORD, "new_password": "another-pass-2"}
    response = client.put("/api/auth/password", json=body, headers=old)
    assert response.status_code == 200
    assert client.get("/api/auth/me", headers=old).status_code == 401
    assert client.get("/api/auth/me", headers=bearer(response)).status_code == 200
    assert login(client).status_code == 401


def test_role_check_blocks_other_roles(app, client):
    @app.get("/test-admin-only")
    @roles_required("admin")
    def admin_only():
        return {"ok": True}

    add_user()
    add_user(role="admin", email="admin@smartmunicipal.test")
    assert client.get("/test-admin-only", headers=bearer(login(client))).status_code == 403
    admin = login(client, email="admin@smartmunicipal.test")
    assert client.get("/test-admin-only", headers=bearer(admin)).status_code == 200
