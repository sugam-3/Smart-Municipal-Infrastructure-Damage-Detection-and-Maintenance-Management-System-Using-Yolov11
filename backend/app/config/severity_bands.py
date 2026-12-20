"""Severity bands and priority points, in one place so they are easy to review and change.

STATUS: DRAFT. These numbers are based on common pavement and structure inspection
practice, not on a standard adopted by the municipality. They must be confirmed by the
project supervisor or the municipal engineer before the system is described as using
a "standard". Edit the values here; nothing else needs to change.

Real size is the LONGER side of the marked box, in millimetres, so it is only an
approximation of the damage (a diagonal crack's box is shorter than the crack itself).
Each class lists (minimum size in mm, level) pairs checked from the top, then the
level that applies below all of them.
"""

BANDS_STATUS = "draft"

MM_BANDS = {
    "Pothole": ([(600, "Critical"), (300, "High"), (150, "Medium")], "Low"),
    "Road Crack": ([(2000, "High"), (500, "Medium")], "Low"),
    "Building Crack": ([(1500, "Critical"), (500, "High")], "Medium"),
    "Bridge Crack": ([(1000, "Critical"), (300, "High")], "Medium"),
}

# Priority score, 0 to 100: points for the worst severity, plus a little for how many
# separate damage areas were found. Level cut-offs map the score to a task priority.
SEVERITY_POINTS = {"Low": 10, "Medium": 35, "High": 60, "Critical": 80}
POINTS_PER_EXTRA_DETECTION = 2
MAX_EXTRA_POINTS = 10
PRIORITY_LEVELS = [(75, "urgent"), (50, "high"), (25, "normal")]  # below all: "low"

# Context points from OpenStreetMap (DRAFT, like the bands above). The road is the busiest
# road within ROAD_RADIUS_M of the damage; each kind of sensitive place within PLACE_RADIUS_M
# counts once. A busy road or a school nearby raises the priority, never the severity.
ROAD_RADIUS_M = 30
PLACE_RADIUS_M = 200
ROAD_POINTS = {
    "motorway": 10, "trunk": 10, "primary": 10, "secondary": 7, "tertiary": 5,
    "residential": 3, "unclassified": 2, "living_street": 2, "service": 0,
}
PLACE_POINTS = {"hospital": 5, "school": 4, "kindergarten": 4, "college": 4, "clinic": 3}
MAX_PLACE_POINTS = 10
