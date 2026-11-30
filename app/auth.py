"""Authentication utilities: bcrypt password hashing, JWT tokens, and request auth."""

from __future__ import annotations

from datetime import datetime, timedelta, timezone
from typing import Any

import bcrypt
import jwt
from starlette.requests import Request
from starlette.responses import Response

from app import config, database


def hash_password(plain_password: str) -> str:
    """Hash a plaintext password using bcrypt."""
    salt = bcrypt.gensalt()
    return bcrypt.hashpw(plain_password.encode("utf-8"), salt).decode("utf-8")


def verify_password(plain_password: str, password_hash: str) -> bool:
    """Verify a plaintext password against a stored bcrypt hash."""
    try:
        return bcrypt.checkpw(plain_password.encode("utf-8"), password_hash.encode("utf-8"))
    except ValueError:
        return False


def create_access_token(user: dict[str, Any], remember_me: bool = False) -> str:
    """Sign a JWT access token for the given user."""
    ttl = config.REMEMBER_TTL_SECONDS if remember_me else config.TOKEN_TTL_SECONDS
    now = datetime.now(timezone.utc)
    payload = {
        "userId": user["_id"],
        "authVersion": user.get("authVersion", 0),
        "iat": now,
        "exp": now + timedelta(seconds=ttl),
    }
    return jwt.encode(payload, config.JWT_SECRET, algorithm="HS256")


def decode_access_token(token: str) -> dict[str, Any] | None:
    """Decode and validate a JWT access token."""
    try:
        return jwt.decode(token, config.JWT_SECRET, algorithms=["HS256"])
    except jwt.PyJWTError:
        return None


def set_session_cookie(response: Response, user: dict[str, Any], remember_me: bool = True) -> str:
    """Attach an HTTP-only JWT session cookie and return the token."""
    token = create_access_token(user, remember_me=remember_me)
    response.headers["Cache-Control"] = "no-store"
    response.set_cookie(
        key=config.SESSION_COOKIE,
        value=token,
        httponly=True,
        samesite="lax",
        secure=config.APP_ENV == "production",
        path="/",
        max_age=config.REMEMBER_TTL_SECONDS if remember_me else None,
    )
    return token


def clear_session_cookie(response: Response) -> None:
    """Expire the session cookie."""
    response.delete_cookie(key=config.SESSION_COOKIE, path="/")


def extract_token(request: Request) -> str | None:
    """Read JWT token from Authorization Bearer header or session cookie."""
    auth_header = request.headers.get("authorization", "")
    if auth_header.lower().startswith("bearer "):
        token = auth_header[7:].strip()
        if token:
            return token
    cookie_token = request.cookies.get(config.SESSION_COOKIE)
    return cookie_token.strip() if cookie_token else None


def get_authenticated_user(request: Request) -> dict[str, Any] | None:
    """Resolve the current authenticated user from the request, or return None."""
    token = extract_token(request)
    if not token:
        return None
    payload = decode_access_token(token)
    if not payload or not payload.get("userId"):
        return None
    user = database.get_user_by_id(payload["userId"], db_path=config.DB_PATH)
    if not user:
        return None
    if payload.get("authVersion", 0) != user.get("authVersion", 0):
        return None
    return user
