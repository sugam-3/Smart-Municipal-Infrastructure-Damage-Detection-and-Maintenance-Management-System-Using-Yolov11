import pytest

from app.services.duplicates import distance_m
from tests.test_reports import client, create, engineer  # noqa: F401

LAT, LON = 27.7041, 85.3145


def meters_north(m):
    return m / 111_320


def nearby(client, headers, **params):
    params.setdefault("latitude", LAT)
    params.setdefault("longitude", LON)
    return client.get("/api/inspections/nearby", query_string=params, headers=headers)


def test_distance_is_about_right():
    assert distance_m(LAT, LON, LAT + meters_north(10), LON) == pytest.approx(10, abs=0.2)
    assert distance_m(LAT, LON, LAT, LON) == 0


def test_finds_only_inspections_inside_the_radius(client, engineer):
    _, headers = engineer
    inside = create(client, headers, latitude=LAT + meters_north(10), longitude=LON)
    create(client, headers, latitude=LAT + meters_north(40), longitude=LON)
    found = nearby(client, headers).get_json()["data"]
    assert [row["id"] for row in found] == [inside["id"]]
    assert found[0]["distance_m"] == pytest.approx(10, abs=0.5)
    assert found[0]["reference_code"] == inside["reference_code"]


def test_edge_of_the_radius_and_ordering(client, engineer):
    _, headers = engineer
    far = create(client, headers, latitude=LAT + meters_north(14), longitude=LON)
    near = create(client, headers, latitude=LAT + meters_north(3), longitude=LON)
    create(client, headers, latitude=LAT + meters_north(16), longitude=LON)
    ids = [r["id"] for r in nearby(client, headers).get_json()["data"]]
    assert ids == [near["id"], far["id"]]


def test_category_filter_exclusion_and_deleted(client, engineer):
    _, headers = engineer
    road = create(client, headers, category="road", latitude=LAT, longitude=LON)
    bridge = create(client, headers, category="bridge", latitude=LAT, longitude=LON)
    assert len(nearby(client, headers).get_json()["data"]) == 2
    only_road = nearby(client, headers, category="road").get_json()["data"]
    assert [r["id"] for r in only_road] == [road["id"]]
    others = nearby(client, headers, exclude_id=road["id"]).get_json()["data"]
    assert [r["id"] for r in others] == [bridge["id"]]
    client.delete(f"/api/inspections/{bridge['id']}", headers=headers)
    assert [r["id"] for r in nearby(client, headers).get_json()["data"]] == [road["id"]]


def test_validation(client, engineer):
    _, headers = engineer
    assert client.get("/api/inspections/nearby", headers=headers).status_code == 422
    assert nearby(client, headers, latitude=999).status_code == 422
    assert client.get("/api/inspections/nearby?latitude=1&longitude=1").status_code == 401
