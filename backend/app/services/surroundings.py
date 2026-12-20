"""Roads and sensitive places near the damage, from OpenStreetMap's Overpass service.

Only the coordinates leave the system. The lookup is switched off by default
(OSM_CONTEXT_ENABLED) and runs only when an engineer asks for it, never on its own. If the
service is down or slow the inspection is unchanged and nothing else depends on it.
The result is stored, so reports and the priority score do not call the service again.
"""
import json
import urllib.error
import urllib.parse
import urllib.request

from flask import current_app

from app.config import severity_bands as bands
from app.extensions import db
from app.services import audit
from app.services.duplicates import distance_m
from app.utils.errors import ApiError
from app.utils.time import utcnow

SOURCE = "OpenStreetMap contributors (Overpass API)"
USER_AGENT = "SmartMunicipal/1.0 (final-year student project)"


class ContextError(Exception):
    pass


def _query(lat, lon):
    places = "|".join(bands.PLACE_POINTS)
    roads = "|".join(bands.ROAD_POINTS)
    return (
        "[out:json][timeout:10];"
        f'way["highway"~"^({roads})$"](around:{bands.ROAD_RADIUS_M},{lat:.6f},{lon:.6f});out tags;'
        f'nwr["amenity"~"^({places})$"](around:{bands.PLACE_RADIUS_M},{lat:.6f},{lon:.6f});out tags center;'
    )


def _request(query):
    """One call to Overpass. Tests replace this function; they never reach the network."""
    url = current_app.config["OVERPASS_URL"]
    body = urllib.parse.urlencode({"data": query}).encode()
    request = urllib.request.Request(url, data=body, headers={"User-Agent": USER_AGENT})
    try:
        with urllib.request.urlopen(request, timeout=current_app.config["OVERPASS_TIMEOUT_S"]) as r:
            return json.loads(r.read().decode())
    except (urllib.error.URLError, TimeoutError, ValueError, OSError) as error:
        current_app.logger.warning("Overpass request failed: %s", error)
        raise ContextError("The map service could not be reached.") from error


def parse(result, lat, lon):
    """Turn an Overpass answer into the small structure that is stored."""
    if not isinstance(result, dict) or "elements" not in result:
        raise ContextError("The map service gave an unexpected answer.")
    if "runtime error" in str(result.get("remark", "")):
        raise ContextError("The map service was too busy.")
    road, places = None, {}
    for element in result["elements"]:
        tags = element.get("tags") or {}
        kind = tags.get("highway")
        if kind in bands.ROAD_POINTS:
            if road is None or bands.ROAD_POINTS[kind] > bands.ROAD_POINTS[road["class"]]:
                road = {"class": kind, "name": tags.get("name")}
        kind = tags.get("amenity")
        if kind in bands.PLACE_POINTS:
            point = element if "lat" in element else element.get("center") or {}
            if "lat" not in point or "lon" not in point:
                continue
            distance = round(distance_m(lat, lon, point["lat"], point["lon"]))
            if distance <= bands.PLACE_RADIUS_M and (
                kind not in places or distance < places[kind]["distance_m"]
            ):
                places[kind] = {"kind": kind, "name": tags.get("name"), "distance_m": distance}
    return {
        "source": SOURCE,
        "road_radius_m": bands.ROAD_RADIUS_M,
        "place_radius_m": bands.PLACE_RADIUS_M,
        "road": road,
        "places": sorted(places.values(), key=lambda p: p["distance_m"]),
    }


def points(context):
    """(road points, place points) for the priority score."""
    if not context:
        return 0, 0
    road = context.get("road")
    road_points = bands.ROAD_POINTS.get(road["class"], 0) if road else 0
    place_points = min(
        bands.MAX_PLACE_POINTS,
        sum(bands.PLACE_POINTS.get(p["kind"], 0) for p in context.get("places", [])),
    )
    return road_points, place_points


def describe(inspection):
    if not inspection.context_json:
        return None
    return {**inspection.context_json, "fetched_at": inspection.context_fetched_at}


def fetch(user, inspection):
    """Look up the surroundings and keep them. Raises ApiError; changes nothing on failure."""
    if not current_app.config["OSM_CONTEXT_ENABLED"]:
        raise ApiError(503, "context_disabled", "The surroundings lookup is switched off.")
    if not (user.role == "admin" or inspection.engineer_id == user.id):
        raise ApiError(403, "forbidden", "You can only do this on your own inspections.")
    if inspection.status == "reviewed":
        raise ApiError(409, "already_reviewed", "A reviewed inspection cannot be changed.")
    lat, lon = float(inspection.latitude), float(inspection.longitude)
    try:
        context = parse(_request(_query(lat, lon)), lat, lon)
    except ContextError as error:
        raise ApiError(503, "context_unavailable",
                       f"{error} Try again later; the inspection is unchanged.") from error
    inspection.context_json = context
    inspection.context_fetched_at = utcnow()
    audit.record(user, "context_fetched", "inspection", inspection.id,
                 {"road": (context["road"] or {}).get("class"), "places": len(context["places"])})
    db.session.flush()
    runs = inspection.detection_runs
    if runs and runs[-1].status == "completed":
        from app.services import reports  # here to avoid a circular import

        reports.create_snapshot(user, inspection)  # the priority now rests on this context
