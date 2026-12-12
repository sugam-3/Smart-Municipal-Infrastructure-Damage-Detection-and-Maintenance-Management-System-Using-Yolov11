import os


def _required(name):
    value = os.environ.get(name)
    if not value:
        raise RuntimeError(f"{name} is missing. Add it to backend/.env.")
    return value


class Config:
    """Settings read from environment variables (loaded from .env)."""

    def __init__(self):
        self.SECRET_KEY = _required("SECRET_KEY")
        self.SQLALCHEMY_DATABASE_URI = _required("DATABASE_URL")
        # Replace connections that MySQL closed while the app was idle.
        self.SQLALCHEMY_ENGINE_OPTIONS = {"pool_pre_ping": True}