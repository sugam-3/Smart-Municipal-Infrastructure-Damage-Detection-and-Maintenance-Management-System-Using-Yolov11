"""OpenStreetMap surroundings: parsing, failure handling, the switch, and the priority effect.
The network is never used: the Overpass call is replaced with canned answers."""
import pytest

from app.extensions import db
from app.models import Report
from app.services import surroundings
from app.services.surroundings import ContextError, parse, points
from test_reports import client, engineer, versions  # noqa: F401
from test_severity_override import first_detection

LAT, LON = 27.7, 85.3


def way(kind, name=None):
    tags = {"highway": kind}
    if name:
        tags["name"] = name
    return {"type": "way", "id": 1, "tags": tags}


def amenity(kind, dlat=0.0, name=None, lat=LAT, lon=LON):
    return {"type": "node", "id": 2, "lat": lat + dlat, "lon": lon,
            "tags": {"amenity": kind, **({"name": name} if name else {})}}


def test_parse_picks_busiest_road_and_nearest_place_of_each_kind():
    result = {"elements": [
        way("residential", "Lane"), way("primary", "Ring Road"), way("footway"),
        amenity("school", 0.001, "Far School"), amenity("school", 0.0005, "Near School"),
        amenity("hospital", 0.0015),
        {"type": "way", "id": 3, "center": {"lat": LAT + 0.0003, "lon": LON},
         "tags": {"amenity": "clinic"}},
        amenity("hospital", 0.01),  # beyond 200 m
    ]}
    context = parse(result, LAT, LON)
    assert context["road"] == {"class": "primary", "name": "Ring Road"}
    kinds = {p["kind"]: p for p in context["places"]}
    assert kinds["school"]["name"] == "Near School"
    assert set(kinds) == {"school", "hospital", "clinic"}
    assert [p["distance_m"] for p in context["places"]] == sorted(p["distance_m"] for p in context["places"])
    assert kinds["hospital"]["distance_m"] <= 200


def test_parse_rejects_bad_answers():
    with pytest.raises(ContextError):
        parse({"nope": 1}, LAT, LON)
    with pytest.raises(ContextError):
        parse({"elements": [], "remark": "runtime error: Query timed out"}, LAT, LON)


def test_points_are_capped():
    assert points(None) == (0, 0)
    assert points({"road": {"class": "primary"}, "places": []}) == (10, 0)
    many = [{"kind": k} for k in ("hospital", "school", "kindergarten", "college", "clinic")]
    assert points({"road": None, "places": many}) == (0, 10)


@pytest.fixture
def on(app):
    app.config["OSM_CONTEXT_ENABLED"] = True
    yield
    app.config["OSM_CONTEXT_ENABLED"] = False


def post(client, headers, item):
    return client.post(f"/api/inspections/{item['id']}/context", headers=headers)


def test_switched_off_by_default(client, engineer, monkeypatch):
    _, headers = engineer
    item, _ = first_detection(client, headers)
    assert item["context_available"] is False
    called = []
    monkeypatch.setattr(surroundings, "_request", lambda q: called.append(q))
    r = post(client, headers, item)
    assert r.status_code == 503 and r.get_json()["error"]["code"] == "context_disabled"
    assert called == []


def test_lookup_stores_context_raises_priority_and_adds_a_report_version(client, engineer, on, monkeypatch):
    _, headers = engineer
    item, _ = first_detection(client, headers)
    before = client.get(f"/api/inspections/{item['id']}", headers=headers).get_json()["data"]
    assert before["context_available"] is True and before["context"] is None
    seen = []
    def fake(query):
        seen.append(query)
        lat, lon = float(before["latitude"]), float(before["longitude"])
        return {"elements": [way("primary", "Ring Road"),
                             amenity("school", 0.0005, "Near School", lat, lon)]}
    monkeypatch.setattr(surroundings, "_request", fake)
    versions_before = len(versions(item["id"]))
    r = post(client, headers, item)
    assert r.status_code == 200
    data = r.get_json()["data"]
    assert data["context"]["road"] == {"class": "primary", "name": "Ring Road"}
    assert data["context"]["places"][0]["kind"] == "school"
    names = [f["name"] for f in data["priority"]["factors"]]
    assert "Road type" in names and "Sensitive places nearby" in names
    assert data["priority"]["score"] == before["priority"]["score"] + 10 + 4
    assert data["priority"]["has_context"] is True
    assert "around:30" in seen[0] and "around:200" in seen[0]
    assert len(versions(item["id"])) == versions_before + 1


def test_failure_changes_nothing(client, engineer, on, monkeypatch):
    _, headers = engineer
    item, _ = first_detection(client, headers)
    def boom(query):
        raise ContextError("The map service could not be reached.")
    monkeypatch.setattr(surroundings, "_request", boom)
    count = len(versions(item["id"]))
    r = post(client, headers, item)
    assert r.status_code == 503 and r.get_json()["error"]["code"] == "context_unavailable"
    after = client.get(f"/api/inspections/{item['id']}", headers=headers).get_json()["data"]
    assert after["context"] is None
    assert len(versions(item["id"])) == count


def test_only_the_owner_or_admin_may_look_up(client, engineer, on, monkeypatch):
    from test_inspections import person
    _, headers = engineer
    item, _ = first_detection(client, headers)
    monkeypatch.setattr(surroundings, "_request", lambda q: {"elements": []})
    _, other = person(client, "engineer", email="second.engineer@example.com")
    assert post(client, other, item).status_code == 403
    _, officer = person(client, "officer")
    assert post(client, officer, item).status_code == 403
    assert post(client, headers, item).status_code == 200
