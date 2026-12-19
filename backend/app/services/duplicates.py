"""Finds inspections already recorded close to a point, so the same damage is not entered twice."""
import math

from flask import current_app
from sqlalchemy import select

from app.extensions import db
from app.models import Inspection

EARTH_RADIUS_M = 6_371_000
METERS_PER_DEGREE = 111_320


def distance_m(lat1, lon1, lat2, lon2):
    """Great-circle distance in meters (haversine)."""
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dp = p2 - p1
    dl = math.radians(lon2 - lon1)
    a = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    return 2 * EARTH_RADIUS_M * math.asin(math.sqrt(a))


def nearby(latitude, longitude, category=None, exclude_id=None, radius_m=None):
    """Inspections within radius_m of the point, nearest first. Removed ones are ignored."""
    radius = radius_m or current_app.config["DUPLICATE_RADIUS_M"]
    # A small box in the database narrows the search; the exact distance is checked after.
    lat_span = radius / METERS_PER_DEGREE
    lon_span = radius / (METERS_PER_DEGREE * max(math.cos(math.radians(latitude)), 0.01))
    query = select(Inspection).where(
        Inspection.deleted_at.is_(None),
        Inspection.latitude.between(latitude - lat_span, latitude + lat_span),
        Inspection.longitude.between(longitude - lon_span, longitude + lon_span),
    )
    if category:
        query = query.where(Inspection.category == category)
    if exclude_id:
        query = query.where(Inspection.id != exclude_id)

    found = []
    for item in db.session.scalars(query):
        meters = distance_m(latitude, longitude, float(item.latitude), float(item.longitude))
        if meters <= radius:
            found.append({
                "id": item.id,
                "reference_code": item.reference_code,
                "category": item.category,
                "status": item.status,
                "overall_severity": item.overall_severity,
                "address": item.address,
                "created_at": item.created_at,
                "distance_m": round(meters, 1),
            })
    found.sort(key=lambda row: row["distance_m"])
    return found[:20]
