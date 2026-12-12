import os


class Config:
    """Settings read from environment variables (loaded from .env)."""

    def __init__(self):
        self.SECRET_KEY = os.environ.get("SECRET_KEY")
        if not self.SECRET_KEY:
            raise RuntimeError(
                "SECRET_KEY is missing. Copy .env.example to .env and set it."
            )