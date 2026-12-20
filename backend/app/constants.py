"""The fixed values used across the system, defined once."""

ROLES = ("engineer", "officer", "admin")
ACCOUNT_STATUSES = ("pending", "active", "disabled")

# Add a new infrastructure type or damage class here; no table change is needed.
CATEGORIES = ("road", "building", "bridge")
DAMAGE_CLASSES = ("Pothole", "Road Crack", "Building Crack", "Bridge Crack")

SEVERITIES = ("Low", "Medium", "High", "Critical")
SEVERITY_SOURCES = ("rule", "engineer")

INSPECTION_STATUSES = ("submitted", "processing", "completed", "failed", "reviewed")
DETECTION_STATUSES = ("pending", "damage_found", "no_damage", "failed")
REVIEW_OUTCOMES = ("maintenance_required", "no_action")
LOCATION_SOURCES = ("gps", "manual")

IMAGE_KINDS = ("inspection", "post_repair")
RUN_STATUSES = ("completed", "failed")

TASK_STATUSES = ("pending", "assigned", "in_progress", "completed", "cancelled")
TASK_PRIORITIES = ("low", "normal", "high", "urgent")
# Result of the repair checks: all passed / a check failed / some checks could not be made.
REPAIR_OUTCOMES = ("verified", "flagged", "needs_review")
