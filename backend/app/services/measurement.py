"""Real-world sizes from a photo, using a scale the engineer marks on it.

The engineer puts an object of known length in the photo (a ruler, an A4 sheet) and marks its
two ends. The pixel distance between the marks and the real length give millimetres per pixel.
Sizes are only as good as that scale: the object and the damage must lie in the same plane, with
the camera facing them. Until segmentation exists, a "size" is the size of the detection's box.
"""
import math

from app.extensions import db
from app.services import audit
from app.services import reports
from app.utils.errors import ApiError
from app.utils.time import utcnow

MIN_MARK_DISTANCE_PX = 50  # marks closer than this give a scale too coarse to trust
MIN_LENGTH_MM = 10
MAX_LENGTH_MM = 10_000


def has_scale(inspection):
    return inspection.calibration_x1 is not None


def length_px(inspection):
    return math.hypot(
        inspection.calibration_x2 - inspection.calibration_x1,
        inspection.calibration_y2 - inspection.calibration_y1,
    )


def mm_per_px(inspection):
    """Millimetres per photo pixel, or None when no scale has been set."""
    if not has_scale(inspection):
        return None
    return float(inspection.calibration_length_mm) / length_px(inspection)


def describe(inspection):
    """The scale as the API shows it, or None."""
    if not has_scale(inspection):
        return None
    return {
        "x1": inspection.calibration_x1,
        "y1": inspection.calibration_y1,
        "x2": inspection.calibration_x2,
        "y2": inspection.calibration_y2,
        "length_mm": float(inspection.calibration_length_mm),
        "length_px": round(length_px(inspection), 1),
        "mm_per_px": round(mm_per_px(inspection), 4),
        "set_by": inspection.calibrated_by,
        "set_at": inspection.calibration_at,
    }


def box_size_mm(scale, x1, y1, x2, y2):
    """Width and height of a box in whole millimetres, or None without a scale."""
    if scale is None:
        return None
    return {
        "width_mm": round((x2 - x1) * scale),
        "height_mm": round((y2 - y1) * scale),
    }


def _photo(inspection):
    for image in inspection.images:
        if image.kind == "inspection":
            return image
    raise ApiError(409, "no_photo", "This inspection has no photo to measure on.")


def _check_editable(user, inspection):
    if not (user.role == "admin" or inspection.engineer_id == user.id):
        raise ApiError(403, "forbidden", "You can only set the scale on your own inspections.")
    if inspection.status == "reviewed":
        raise ApiError(409, "already_reviewed", "A reviewed inspection cannot be changed.")


def _new_version_if_analysed(user, inspection):
    # Detection results now carry sizes, so the saved report must say what scale was used.
    if inspection.detection_runs and inspection.detection_runs[-1].status == "completed":
        from app.services import rules  # here to avoid a circular import

        rules.reapply(user, inspection)  # severity depends on the scale
        reports.create_snapshot(user, inspection)


def set_scale(user, inspection, x1, y1, x2, y2, length_mm):
    _check_editable(user, inspection)
    photo = _photo(inspection)
    problems = {}
    for name, value, limit in (("x1", x1, photo.width), ("x2", x2, photo.width),
                               ("y1", y1, photo.height), ("y2", y2, photo.height)):
        if not 0 <= value < limit:
            problems[name] = f"Must be inside the photo (0 to {limit - 1})."
    if not MIN_LENGTH_MM <= length_mm <= MAX_LENGTH_MM:
        problems["length_mm"] = f"Enter a length from {MIN_LENGTH_MM} to {MAX_LENGTH_MM} mm."
    if problems:
        raise ApiError(422, "validation_error", "Check the scale.", problems)
    if math.hypot(x2 - x1, y2 - y1) < MIN_MARK_DISTANCE_PX:
        raise ApiError(
            422, "marks_too_close",
            "The two marks are too close together. Mark the two ends of the object.",
            {"x2": "Too close to the first mark."},
        )
    inspection.calibration_x1, inspection.calibration_y1 = x1, y1
    inspection.calibration_x2, inspection.calibration_y2 = x2, y2
    inspection.calibration_length_mm = round(length_mm, 1)
    inspection.calibration_by = user.id
    inspection.calibration_at = utcnow()
    audit.record(user, "scale_set", "inspection", inspection.id,
                 {"length_mm": float(inspection.calibration_length_mm)})
    db.session.flush()
    _new_version_if_analysed(user, inspection)


def clear_scale(user, inspection):
    _check_editable(user, inspection)
    if not has_scale(inspection):
        return
    for name in ("x1", "y1", "x2", "y2", "length_mm", "by", "at"):
        setattr(inspection, f"calibration_{name}", None)
    audit.record(user, "scale_cleared", "inspection", inspection.id)
    db.session.flush()
    _new_version_if_analysed(user, inspection)


def polygon_area_mm2(scale, polygon):
    """True area of an outline in square millimetres, or None without a scale or outline.
    Like all sizes here it is approximate and assumes the damage and the reference lie in one plane."""
    if not scale or not polygon or len(polygon) < 3:
        return None
    twice = 0.0
    for (x1, y1), (x2, y2) in zip(polygon, polygon[1:] + polygon[:1]):
        twice += x1 * y2 - x2 * y1
    return round(abs(twice) / 2 * scale * scale)
