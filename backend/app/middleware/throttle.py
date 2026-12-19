"""Limits repeated login and registration attempts.

Counts are kept in this process's memory: simple, needs no extra table, and enough
for a single-server deployment. They reset when the server restarts, and each server
process counts separately. If the system ever runs on several servers, move this to
a shared store such as the database.
"""
import threading
import time
from collections import defaultdict, deque

from flask import current_app, request

from app.utils.errors import ApiError


class Throttle:
    def __init__(self):
        self._events = defaultdict(deque)
        self._lock = threading.Lock()

    def _recent(self, key, window):
        now = time.monotonic()
        events = self._events[key]
        while events and now - events[0] > window:
            events.popleft()
        return events, now

    def wait_seconds(self, key, limit, window):
        """0 if another attempt is allowed, otherwise seconds until one is."""
        with self._lock:
            events, now = self._recent(key, window)
            if len(events) < limit:
                return 0
            return int(window - (now - events[0])) + 1

    def add(self, key, window):
        with self._lock:
            events, now = self._recent(key, window)
            events.append(now)

    def clear(self, key):
        with self._lock:
            self._events.pop(key, None)


def _throttle():
    app = current_app
    if "throttle" not in app.extensions:
        app.extensions["throttle"] = Throttle()
    return app.extensions["throttle"]


def _too_many(seconds):
    error = ApiError(
        429,
        "too_many_attempts",
        f"Too many attempts. Try again in {max(1, (seconds + 59) // 60)} minute(s).",
    )
    error.retry_after = seconds
    return error


def _ip():
    return request.remote_addr or "unknown"


def _login_keys(email):
    return f"login:{_ip()}:{email.lower()}", f"login-ip:{_ip()}"


def check_login(email):
    """Raise 429 if this email from this address, or this address overall, failed too often."""
    cfg = current_app.config
    window = cfg["LOGIN_WINDOW_SECONDS"]
    pair, ip = _login_keys(email)
    wait = max(
        _throttle().wait_seconds(pair, cfg["LOGIN_MAX_FAILURES"], window),
        _throttle().wait_seconds(ip, cfg["LOGIN_MAX_FAILURES_PER_IP"], window),
    )
    if wait:
        raise _too_many(wait)


def login_failed(email):
    window = current_app.config["LOGIN_WINDOW_SECONDS"]
    pair, ip = _login_keys(email)
    _throttle().add(pair, window)
    _throttle().add(ip, window)


def login_succeeded(email):
    _throttle().clear(_login_keys(email)[0])


def check_register():
    cfg = current_app.config
    key = f"register:{_ip()}"
    window = cfg["REGISTER_WINDOW_SECONDS"]
    wait = _throttle().wait_seconds(key, cfg["REGISTER_MAX"], window)
    if wait:
        raise _too_many(wait)
    _throttle().add(key, window)
