import pytest

from app.extensions import db
from app.models import Inspection, MaintenanceTask
from test_inspections import ROAD, create, person, photo_bytes, send


@pytest.fixture
def client(app):
    return app.test_client()


@pytest.fixture
def engineer(client):
    return person(client, "engineer")


def add(client, headers, **fields):
    """An inspection at a chosen place; each gets its own photo."""
    add.count = getattr(add, "count", 0) + 1
    r = send(client, headers, {**ROAD, **fields}, photo_bytes(640 + add.count, 480))
    assert r.status_code == 201, r.get_json()
    return r.get_json()["data"]


def ids(response):
    return {m["id"] for m in response.get_json()["data"]}


def test_markers_and_filters(client, engineer):
    _, h = engineer
    a = add(client, h, latitude=27.70, longitude=85.30, ward_no=3)
    b = add(client, h, latitude=27.80, longitude=85.40, category="bridge")
    c = add(client, h, latitude=28.50, longitude=84.00, category="building")
    everything = client.get("/api/locations", headers=h)
    assert ids(everything) == {a["id"], b["id"], c["id"]}
    marker = next(m for m in everything.get_json()["data"] if m["id"] == a["id"])
    assert marker["latitude"] == 27.7 and marker["task"] is None
    assert set(marker) >= {"reference_code", "category", "status", "overall_severity", "ward_no", "captured_at"}

    box = "min_lat=27.6&max_lat=27.9&min_lng=85.2&max_lng=85.5"
    assert ids(client.get(f"/api/locations?{box}", headers=h)) == {a["id"], b["id"]}
    assert ids(client.get("/api/locations?category=building", headers=h)) == {c["id"]}
    assert ids(client.get("/api/locations?ward_no=3", headers=h)) == {a["id"]}
    for item in (a, b, c):
        if item["overall_severity"]:
            hit = ids(client.get(f"/api/locations?severity={item['overall_severity']}", headers=h))
            assert item["id"] in hit
    assert ids(client.get("/api/locations?status=reviewed", headers=h)) == set()


def test_limit_and_truncation(client, engineer):
    for n in range(3):
        add(client, engineer[1], latitude=27.7 + n / 100)
    body = client.get("/api/locations?limit=2", headers=engineer[1]).get_json()
    assert body["meta"] == {"returned": 2, "total": 3, "truncated": True}


@pytest.mark.parametrize("query", [
    "min_lat=27", "min_lat=28&max_lat=27&min_lng=1&max_lng=2", "severity=Severe",
    "limit=0", "limit=5000", "min_lat=99&max_lat=99&min_lng=1&max_lng=2",
])
def test_bad_queries(client, engineer, query):
    assert client.get(f"/api/locations?{query}", headers=engineer[1]).status_code == 422


def test_officer_sees_only_assigned_and_latest_task(client, engineer):
    officer, oh = person(client, "officer")
    mine, other = add(client, engineer[1]), add(client, engineer[1])
    for number, state in enumerate(("cancelled", "assigned"), start=1):
        db.session.add(MaintenanceTask(
            reference_code=f"MT-T-{number}", inspection_id=mine["id"], created_by=engineer[0].id,
            assigned_to=officer.id, status=state))
    db.session.commit()
    body = client.get("/api/locations", headers=oh).get_json()
    assert [m["id"] for m in body["data"]] == [mine["id"]]
    assert body["data"][0]["task"]["status"] == "assigned"
    assert ids(client.get("/api/locations?task_status=assigned", headers=engineer[1])) == {mine["id"]}
    assert other["id"] not in ids(client.get("/api/locations", headers=oh))


def test_deleted_hidden_and_login_needed(client, engineer):
    item = add(client, engineer[1])
    client.delete(f"/api/inspections/{item['id']}", headers=engineer[1])
    assert client.get("/api/locations", headers=engineer[1]).get_json()["data"] == []
    assert db.session.get(Inspection, item["id"]) is not None
    assert client.get("/api/locations").status_code == 401
