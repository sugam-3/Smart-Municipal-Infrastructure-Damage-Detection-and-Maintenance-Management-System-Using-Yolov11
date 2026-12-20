"""The rules engine: severity recomputed when the scale changes, and the priority score.

Severity bands and priority points live in app/config/severity_bands.py (draft values).
An engineer's manual severity is never overwritten; only the system's own value moves.
"""
from app.config import severity_bands as bands
from app.services import audit, measurement, severity, surroundings


def _latest_completed(inspection):
    run = inspection.detection_runs[-1] if inspection.detection_runs else None
    return run if run is not None and run.status == "completed" else None


def basis(inspection):
    """What severity is judged on: real size when the photo has a scale."""
    return "mm" if measurement.has_scale(inspection) else "photo_share"


def reapply(user, inspection):
    """Recompute the system severity of the latest run's detections. Returns how many changed."""
    run = _latest_completed(inspection)
    if run is None:
        return 0
    scale = measurement.mm_per_px(inspection)
    changed = 0
    for d in run.detections:
        level, _ = severity.evaluate(
            d.class_name, (d.x1, d.y1, d.x2, d.y2), run.image.width, run.image.height, scale
        )
        if level != d.system_severity:
            d.system_severity = level
            changed += 1
        if d.severity_source == "rule" and d.severity != level:
            d.severity = level
    inspection.overall_severity = severity.highest(d.severity for d in run.detections)
    if changed:
        audit.record(user, "severity_recomputed", "inspection", inspection.id,
                     {"basis": basis(inspection), "changed": changed})
    return changed


def priority(inspection):
    """Score 0 to 100 with the points that make it up, or None when no damage was found."""
    run = _latest_completed(inspection)
    if run is None or not run.detections:
        return None
    worst = severity.highest(d.severity for d in run.detections)
    factors = [{"name": "Worst severity", "points": bands.SEVERITY_POINTS[worst],
                "note": f"{worst} damage found"}]
    extra = min(bands.MAX_EXTRA_POINTS,
                (len(run.detections) - 1) * bands.POINTS_PER_EXTRA_DETECTION)
    if extra:
        factors.append({"name": "Several damage areas", "points": extra,
                        "note": f"{len(run.detections)} areas on the photo"})
    road_points, place_points = surroundings.points(inspection.context_json)
    if road_points:
        factors.append({"name": "Road type", "points": road_points,
                        "note": f"{inspection.context_json['road']['class']} road within "
                                f"{bands.ROAD_RADIUS_M} m"})
    if place_points:
        names = ", ".join(p["kind"] for p in inspection.context_json["places"])
        factors.append({"name": "Sensitive places nearby", "points": place_points,
                        "note": f"{names} within {bands.PLACE_RADIUS_M} m"})
    score = min(100, sum(f["points"] for f in factors))
    level = next((name for floor, name in bands.PRIORITY_LEVELS if score >= floor), "low")
    return {"score": score, "level": level, "basis": basis(inspection),
            "bands_status": bands.BANDS_STATUS,
            "has_context": bool(inspection.context_json), "factors": factors}
