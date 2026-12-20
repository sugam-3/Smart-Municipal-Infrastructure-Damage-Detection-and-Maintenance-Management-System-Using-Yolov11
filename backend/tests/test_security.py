"""Security checks: throttling, role matrix, tokens, headers, uploads."""
import io

import jwt as pyjwt
import pytest

from tests.test_users import PASSWORD, add_user, sign_in


@pytest.fixture
def client(app):
    return app.test_client()


def attempt(client, email, password):
    return client.post("/api/auth/login", json={"email": email, "password": password})


# ---------- login throttling ----------

def test_repeated_wrong_passwords_are_slowed_down(client, app):
    add_user("engineer")
    email = "engineer@smartmunicipal.test"
    limit = app.config["LOGIN_MAX_FAILURES"]
    for _ in range(limit):
        assert attempt(client, email, "wrong-password").status_code == 401
    blocked = attempt(client, email, "wrong-password")
    assert blocked.status_code == 429
    assert blocked.get_json()["error"]["code"] == "too_many_attempts"
    assert int(blocked.headers["Retry-After"]) > 0
    # even the right password waits, so guessing cannot succeed during the block
    assert attempt(client, email, PASSWORD).status_code == 429


def test_one_email_being_blocked_does_not_block_others(client, app):
    add_user("engineer")
    other = add_user("officer")
    for _ in range(app.config["LOGIN_MAX_FAILURES"]):
        attempt(client, "engineer@smartmunicipal.test", "nope")
    assert attempt(client, other.email, PASSWORD).status_code == 200


def test_success_resets_the_failure_count(client, app):
    user = add_user("engineer")
    limit = app.config["LOGIN_MAX_FAILURES"]
    for _ in range(limit - 1):
        attempt(client, user.email, "nope")
    assert attempt(client, user.email, PASSWORD).status_code == 200
    for _ in range(limit - 1):
        assert attempt(client, user.email, "nope").status_code == 401


def test_unknown_emails_are_throttled_too(client, app):
    for _ in range(app.config["LOGIN_MAX_FAILURES"]):
        assert attempt(client, "ghost@example.com", "x" * 8).status_code == 401
    assert attempt(client, "ghost@example.com", "x" * 8).status_code == 429


def test_block_ends_after_the_window(client, app, monkeypatch):
    import app.middleware.throttle as t

    user = add_user("engineer")
    for _ in range(app.config["LOGIN_MAX_FAILURES"]):
        attempt(client, user.email, "nope")
    assert attempt(client, user.email, PASSWORD).status_code == 429
    real = t.time.monotonic
    monkeypatch.setattr(t.time, "monotonic", lambda: real() + app.config["LOGIN_WINDOW_SECONDS"] + 5)
    assert attempt(client, user.email, PASSWORD).status_code == 200


def test_account_requests_are_limited(client, app):
    limit = app.config["REGISTER_MAX"]
    for i in range(limit):
        body = {"full_name": "Person", "email": f"p{i}@example.com", "password": PASSWORD}
        assert client.post("/api/auth/register", json=body).status_code == 201
    body = {"full_name": "Person", "email": "late@example.com", "password": PASSWORD}
    assert client.post("/api/auth/register", json=body).status_code == 429


# ---------- role matrix ----------

ROLES = ["admin", "engineer", "officer"]
# (method, path, roles that may call it). Id 999999 does not exist, so a permitted
# call ends in 404/400/422, never 401 or 403.
MATRIX = [
    ("GET", "/api/users", {"admin"}),
    ("POST", "/api/users", {"admin"}),
    ("GET", "/api/users/officers", {"admin", "engineer"}),
    ("GET", "/api/users/999999", {"admin"}),
    ("PUT", "/api/users/999999", {"admin"}),
    ("DELETE", "/api/users/999999", {"admin"}),
    ("GET", "/api/audit-logs", {"admin"}),
    ("GET", "/api/dashboard/engineer", {"admin", "engineer"}),
    ("GET", "/api/dashboard/maintenance", {"officer"}),
    ("GET", "/api/dashboard/admin", {"admin"}),
    ("GET", "/api/inspections", {"admin", "engineer"}),
    ("POST", "/api/inspections", {"engineer"}),
    ("GET", "/api/inspections/nearby", {"admin", "engineer"}),
    ("GET", "/api/inspections/999999", {"admin", "engineer", "officer"}),
    ("PUT", "/api/inspections/999999", {"admin", "engineer"}),
    ("DELETE", "/api/inspections/999999", {"admin", "engineer"}),
    ("PATCH", "/api/inspections/999999/review", {"engineer"}),
    ("PUT", "/api/inspections/999999/calibration", {"admin", "engineer"}),
    ("DELETE", "/api/inspections/999999/calibration", {"admin", "engineer"}),
    ("POST", "/api/inspections/999999/context", {"admin", "engineer"}),
    ("POST", "/api/inspections/999999/summary/draft", {"admin", "engineer"}),
    ("PUT", "/api/inspections/999999/summary", {"admin", "engineer"}),
    ("POST", "/api/maintenance/999999/verify", {"admin", "engineer"}),
    ("POST", "/api/inspections/999999/detect", {"admin", "engineer"}),
    ("GET", "/api/inspections/999999/detections", {"admin", "engineer", "officer"}),
    ("PATCH", "/api/detections/999999/severity", {"engineer"}),
    ("GET", "/api/images/999999", {"admin", "engineer", "officer"}),
    ("POST", "/api/maintenance", {"engineer"}),
    ("PUT", "/api/maintenance/999999", {"admin", "engineer"}),
    ("PATCH", "/api/maintenance/999999/status", {"admin", "engineer", "officer"}),
    ("GET", "/api/reports/999999", {"admin", "engineer", "officer"}),
    ("GET", "/api/reports/999999/pdf", {"admin", "engineer", "officer"}),
]


@pytest.mark.parametrize("method,path,allowed", MATRIX)
def test_role_matrix(client, method, path, allowed):
    tokens = {role: sign_in(client, add_user(role)) for role in ROLES}
    anonymous = client.open(path, method=method, json={})
    assert anonymous.status_code == 401, "no token must be refused"
    for role in ROLES:
        status = client.open(path, method=method, json={}, headers=tokens[role]).status_code
        if role in allowed:
            assert status not in (401, 403), f"{role} should be allowed on {method} {path}, got {status}"
        else:
            assert status == 403, f"{role} must get 403 on {method} {path}, got {status}"


# ---------- tokens ----------

def test_tampered_and_unsigned_tokens_are_refused(client, app):
    user = add_user("engineer")
    headers = sign_in(client, user)
    token = headers["Authorization"].split()[1]
    claims = pyjwt.decode(token, options={"verify_signature": False})
    forged = pyjwt.encode(claims, "not-the-secret", algorithm="HS256")
    unsigned = pyjwt.encode(claims, None, algorithm="none")
    for bad in (forged, unsigned, token[:-3] + "abc", "garbage"):
        response = client.get("/api/auth/me", headers={"Authorization": f"Bearer {bad}"})
        assert response.status_code == 401


def test_a_token_for_a_changed_role_is_dead(client):
    admin = add_user("admin")
    admin_headers = sign_in(client, admin)
    user = add_user("engineer")
    old = sign_in(client, user)
    client.put(f"/api/users/{user.id}", json={"role": "officer"}, headers=admin_headers)
    assert client.get("/api/auth/me", headers=old).status_code == 401


def test_passwords_never_appear_in_responses(client):
    admin = add_user("admin")
    headers = sign_in(client, admin)
    for path in ("/api/auth/me", "/api/users", "/api/audit-logs"):
        text = client.get(path, headers=headers).get_data(as_text=True)
        assert "password" not in text.lower()
        assert "pbkdf2" not in text and "scrypt" not in text


def test_stored_passwords_are_hashed(app):
    from app.models import User

    user = add_user("engineer")
    assert PASSWORD not in user.password_hash
    assert user.password_hash.startswith(("scrypt:", "pbkdf2:"))


# ---------- headers, input ----------

def test_security_headers_are_sent(client):
    response = client.get("/api/health")
    assert response.headers["X-Content-Type-Options"] == "nosniff"
    assert response.headers["X-Frame-Options"] == "DENY"
    assert response.headers["Cache-Control"] == "no-store"


def test_search_text_is_not_executed_as_sql(client):
    admin = add_user("admin")
    headers = sign_in(client, admin)
    for q in ("' OR '1'='1", "x'; DROP TABLE users;--", "%", "_"):
        response = client.get("/api/users", query_string={"q": q}, headers=headers)
        assert response.status_code == 200
    assert client.get("/api/users", headers=headers).get_json()["meta"]["total"] == 1


def test_malformed_json_is_a_clean_error(client):
    response = client.post("/api/auth/login", data="{not json", content_type="application/json")
    assert 400 <= response.status_code < 500
    assert "error" in response.get_json()


# ---------- uploads ----------

def make_inspection_form(photo, name="p.jpg", mime="image/jpeg"):
    return {
        "category": "road",
        "latitude": "27.7",
        "longitude": "85.3",
        "location_source": "manual",
        "photo": (photo, name, mime),
    }


def post_photo(client, headers, photo, name="p.jpg", mime="image/jpeg"):
    return client.post(
        "/api/inspections",
        data=make_inspection_form(photo, name, mime),
        headers=headers,
        content_type="multipart/form-data",
    )


def test_uploads_that_are_not_images_are_refused(client):
    headers = sign_in(client, add_user("engineer"))
    for content, name, mime in [
        (b"<?php echo 1; ?>", "shell.php", "image/jpeg"),
        (b"%PDF-1.4 fake", "doc.pdf", "application/pdf"),
        (b"GIF89a" + b"\x00" * 50, "x.jpg", "image/jpeg"),
        (b"", "empty.jpg", "image/jpeg"),
    ]:
        response = post_photo(client, headers, io.BytesIO(content), name, mime)
        assert response.status_code in (400, 413, 415, 422), (name, response.status_code)


def test_oversized_uploads_are_refused(client, app):
    headers = sign_in(client, add_user("engineer"))
    big = io.BytesIO(b"\xff\xd8\xff" + b"0" * (app.config["MAX_CONTENT_LENGTH"] + 10))
    assert post_photo(client, headers, big).status_code == 413


def test_other_users_cannot_read_a_missing_or_foreign_image_id(client):
    headers = sign_in(client, add_user("officer"))
    assert client.get("/api/images/1", headers=headers).status_code == 404
