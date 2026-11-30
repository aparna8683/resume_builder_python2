"""Application configuration loaded from environment variables."""

from __future__ import annotations

import os
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BASE_DIR / "data"
UPLOADS_DIR = BASE_DIR / "uploads"

APP_ENV = os.getenv("APP_ENV", "development").strip().lower()
HOST = os.getenv("HOST", "127.0.0.1").strip()
PORT = int(os.getenv("PORT", "8000"))

DB_PATH = Path(os.getenv("DB_PATH", str(DATA_DIR / "resume_builder.db")))

_DEFAULT_DEV_SECRET = "dev-only-resume-builder-python-secret-change-in-prod-32bytes"
JWT_SECRET = os.getenv("JWT_SECRET", _DEFAULT_DEV_SECRET)
if APP_ENV == "production" and (
    not os.getenv("JWT_SECRET") or len(JWT_SECRET) < 32
):
    raise RuntimeError("JWT_SECRET must be set to at least 32 characters in production.")

SESSION_COOKIE = "resumify_session"
TOKEN_TTL_SECONDS = 12 * 60 * 60
REMEMBER_TTL_SECONDS = 30 * 24 * 60 * 60

OPENAI_API_KEY = (
    os.getenv("OPENAI_API_KEY") or os.getenv("GEMINI_API_KEY") or ""
).strip()
OPENAI_BASE_URL = os.getenv(
    "OPENAI_BASE_URL",
    "https://generativelanguage.googleapis.com/v1beta/openai",
).rstrip("/")
OPENAI_MODEL = os.getenv("OPENAI_MODEL", "gemini-2.5-flash").strip()
