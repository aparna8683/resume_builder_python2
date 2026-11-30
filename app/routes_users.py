"""User authentication and profile API routes (/api/users/*)."""

from __future__ import annotations

from starlette.requests import Request
from starlette.responses import JSONResponse
from starlette.routing import Route

from app import auth, config, database
from app.validation import EMAIL_RE


async def register_user(request: Request) -> JSONResponse:
    try:
        body = await request.json()
    except Exception:
        body = {}

    name = body.get("name", "")
    email = body.get("email", "")
    password = body.get("password", "")

    if not isinstance(name, str) or not name.strip() or len(name.strip()) > 100:
        return JSONResponse({"message": "Valid name is required"}, status_code=400)
    if not isinstance(email, str) or not EMAIL_RE.match(email.strip()):
        return JSONResponse({"message": "Valid email is required"}, status_code=400)
    if not isinstance(password, str) or not (8 <= len(password) <= 128):
        return JSONResponse({"message": "Password must be between 8 and 128 characters"}, status_code=400)

    normalized_email = email.strip().lower()
    existing, _ = database.get_user_by_email(normalized_email, db_path=config.DB_PATH)
    if existing is not None:
        return JSONResponse({"message": "A user with this email already exists"}, status_code=409)

    user = database.create_user(
        name=name.strip(),
        email=normalized_email,
        password_hash=auth.hash_password(password),
        db_path=config.DB_PATH,
    )
    token = auth.create_access_token(user, remember_me=True)
    response = JSONResponse(
        {
            "message": "Account created successfully",
            "user": user,
            "sessionToken": token,
        },
        status_code=201,
    )
    auth.set_session_cookie(response, user, remember_me=True)
    return response


async def login_user(request: Request) -> JSONResponse:
    try:
        body = await request.json()
    except Exception:
        body = {}

    email = body.get("email", "")
    password = body.get("password", "")
    remember_me = bool(body.get("rememberMe", False))

    if not isinstance(email, str) or not isinstance(password, str) or not email.strip() or not password:
        return JSONResponse({"message": "Email and password are required"}, status_code=400)

    user, password_hash = database.get_user_by_email(email.strip().lower(), db_path=config.DB_PATH)
    if user is None or password_hash is None or not auth.verify_password(password, password_hash):
        return JSONResponse({"message": "Invalid email or password"}, status_code=401)

    token = auth.create_access_token(user, remember_me=remember_me)
    response = JSONResponse(
        {"message": "Login successful", "user": user, "sessionToken": token},
        status_code=200,
    )
    auth.set_session_cookie(response, user, remember_me=remember_me)
    return response


async def logout_user(_request: Request) -> JSONResponse:
    response = JSONResponse({"message": "Logged out successfully"}, status_code=200)
    auth.clear_session_cookie(response)
    return response


async def get_user_data(request: Request) -> JSONResponse:
    user = auth.get_authenticated_user(request)
    if user is None:
        return JSONResponse({"message": "Unauthorized"}, status_code=401)
    return JSONResponse({"user": user}, status_code=200)


async def get_user_resumes(request: Request) -> JSONResponse:
    user = auth.get_authenticated_user(request)
    if user is None:
        return JSONResponse({"message": "Unauthorized"}, status_code=401)
    resumes = database.list_user_resumes(user["_id"], db_path=config.DB_PATH)
    return JSONResponse({"resumes": resumes}, status_code=200)


user_routes = [
    Route("/api/users/register", register_user, methods=["POST"]),
    Route("/api/users/login", login_user, methods=["POST"]),
    Route("/api/users/logout", logout_user, methods=["POST"]),
    Route("/api/users/data", get_user_data, methods=["GET"]),
    Route("/api/users/resumes", get_user_resumes, methods=["GET"]),
]
