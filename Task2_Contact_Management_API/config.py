"""Application configuration. Override with environment variables in production."""
import os

BASE_DIR = os.path.abspath(os.path.dirname(__file__))


class Config:
    SQLALCHEMY_DATABASE_URI = os.environ.get(
        "DATABASE_URL", f"sqlite:///{os.path.join(BASE_DIR, 'contacts.db')}"
    )
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    JSON_SORT_KEYS = False
    # Used to sign login tokens. CHANGE THIS in production (set SECRET_KEY env var).
    SECRET_KEY = os.environ.get("SECRET_KEY", "dev-only-secret-change-me")
    TOKEN_MAX_AGE = 60 * 60 * 24  # login tokens last 24 hours
