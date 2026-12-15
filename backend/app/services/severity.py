"""Severity from the damage size. These thresholds are placeholders, not an engineering
standard, and confidence is deliberately not used. An engineer's review stays final.

Edit RULES to change them. Each class has a measure and a list of
(minimum share, level) pairs, checked from the top; `base` applies below all of them.
"""
from app import constants as c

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


def highest(levels):
    """The most serious of several levels, or None for an empty list."""
    return max(levels, key=c.SEVERITIES.index, default=None)
