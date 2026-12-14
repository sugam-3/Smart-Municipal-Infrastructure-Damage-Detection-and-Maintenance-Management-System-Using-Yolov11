from datetime import datetime, timezone


def utcnow():
    """Current time in UTC, without tzinfo, which is how MySQL DATETIME stores it."""
    return datetime.now(timezone.utc).replace(tzinfo=None)
