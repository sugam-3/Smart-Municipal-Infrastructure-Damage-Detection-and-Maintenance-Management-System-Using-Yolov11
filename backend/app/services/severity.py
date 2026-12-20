"""Severity from the damage size. With a scale it uses millimetres (see
app/config/severity_bands.py); without one it falls back to the share of the photo.
These thresholds are placeholders, not an engineering standard, and confidence is deliberately not used. An engineer's review stays final.

Edit RULES to change them. Each class has a measure and a list of
(minimum share, level) pairs, checked from the top; `base` applies below all of them.
"""
from app import constants as c
from app.config.severity_bands import MM_BANDS

RULES = {
    # Box area as a share of the photo's area.
    "Pothole": ("area", [(0.20, "Critical"), (0.08, "High"), (0.02, "Medium")], "Low"),
    # Longer side of the box as a share of the photo side in the same direction.
    "Road Crack": ("length", [(0.50, "High"), (0.20, "Medium")], "Low"),
    "Building Crack": ("length", [(0.50, "Critical"), (0.20, "High")], "Medium"),
    "Bridge Crack": ("length", [(0.50, "Critical"), (0.20, "High")], "Medium"),
}


def rule_severity(class_name, box, photo_width, photo_height):
    """box = (x1, y1, x2, y2) in pixels."""
    measure, bands, base = RULES[class_name]
    x1, y1, x2, y2 = box
    box_w, box_h = x2 - x1, y2 - y1
    if measure == "area":
        share = (box_w * box_h) / (photo_width * photo_height)
    else:
        share = max(box_w / photo_width, box_h / photo_height)
    for minimum, level in bands:
        if share >= minimum:
            return level
    return base


def mm_severity(class_name, box, mm_per_px):
    """Severity from the real size (longer side of the box, in mm). Draft bands: see
    app/config/severity_bands.py."""
    bands, base = MM_BANDS[class_name]
    x1, y1, x2, y2 = box
    longer = max(x2 - x1, y2 - y1) * mm_per_px
    for minimum, level in bands:
        if longer >= minimum:
            return level
    return base


def evaluate(class_name, box, photo_width, photo_height, mm_per_px=None):
    """(level, basis). Uses real size when the photo has a scale, otherwise the share
    of the photo the box covers."""
    if mm_per_px:
        return mm_severity(class_name, box, mm_per_px), "mm"
    return rule_severity(class_name, box, photo_width, photo_height), "photo_share"


def highest(levels):
    """The most serious of several levels, or None for an empty list."""
    return max(levels, key=c.SEVERITIES.index, default=None)
