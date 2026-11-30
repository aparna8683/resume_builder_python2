"""Resume CRUD and public sharing API routes (/api/resume/*)."""

from __future__ import annotations

import json
import uuid
from pathlib import Path
from typing import Any

from starlette.requests import Request
from starlette.responses import JSONResponse
from starlette.routing import Route

from app import auth, config, database
from app.validation import ValidationError, sanitize_resume_update


async def list_resumes(request: Request) -> JSONResponse:
    user = auth.get_authenticated_user(request)
    if user is None:
        return JSONResponse({"message": "Unauthorized"}, status_code=401)
    resumes = database.list_user_resumes(user["_id"], db_path=config.DB_PATH)
    return JSONResponse({"resumes": resumes}, status_code=200)


async def create_resume(request: Request) -> JSONResponse:
    user = auth.get_authenticated_user(request)
    if user is None:
        return JSONResponse({"message": "Unauthorized"}, status_code=401)
    try:
        body = await request.json()
    except Exception:
        body = {}
    raw_title = body.get("title", "")
    title = raw_title.strip()[:120] if isinstance(raw_title, str) and raw_title.strip() else "Untitled Resume"
    resume = database.create_resume(user_id=user["_id"], title=title, db_path=config.DB_PATH)
    return JSONResponse({"message": "Resume created successfully", "resume": resume}, status_code=201)


async def duplicate_resume(request: Request) -> JSONResponse:
    user = auth.get_authenticated_user(request)
    if user is None:
        return JSONResponse({"message": "Unauthorized"}, status_code=401)
    resume_id = request.path_params["resume_id"]
    copy = database.duplicate_resume(resume_id, user_id=user["_id"], db_path=config.DB_PATH)
    if copy is None:
        return JSONResponse({"message": "Resume not found"}, status_code=404)
    return JSONResponse({"message": "Resume duplicated successfully", "resume": copy}, status_code=201)


async def get_resume_by_id(request: Request) -> JSONResponse:
    user = auth.get_authenticated_user(request)
    if user is None:
        return JSONResponse({"message": "Unauthorized"}, status_code=401)
    resume_id = request.path_params["resume_id"]
    resume = database.get_resume(resume_id, user_id=user["_id"], db_path=config.DB_PATH)
    if resume is None:
        return JSONResponse({"message": "Resume not found"}, status_code=404)
    return JSONResponse({"resume": resume}, status_code=200)


async def get_public_resume_by_id(request: Request) -> JSONResponse:
    resume_id = request.path_params["resume_id"]
    resume = database.get_resume(resume_id, public_only=True, db_path=config.DB_PATH)
    if resume is None:
        return JSONResponse({"message": "Resume not found or is set to private"}, status_code=404)
    safe_resume = {k: v for k, v in resume.items() if k != "userId"}
    return JSONResponse({"resume": safe_resume}, status_code=200)


async def update_resume(request: Request) -> JSONResponse:
    user = auth.get_authenticated_user(request)
    if user is None:
        return JSONResponse({"message": "Unauthorized"}, status_code=401)

    content_type = request.headers.get("content-type", "")
    resume_id: str | None = None
    raw_resume_data: Any = None
    uploaded_image_url: str | None = None

    if "multipart/form-data" in content_type:
        form = await request.form()
        resume_id = form.get("resumeId")
        resume_data_field = form.get("resumeData")
        if isinstance(resume_data_field, str):
            try:
                raw_resume_data = json.loads(resume_data_field)
            except json.JSONDecodeError:
                return JSONResponse({"message": "Invalid resumeData JSON"}, status_code=400)
        image_file = form.get("image")
        if image_file is not None and hasattr(image_file, "read") and getattr(image_file, "filename", ""):
            config.UPLOADS_DIR.mkdir(parents=True, exist_ok=True)
            ext = Path(image_file.filename).suffix.lower() or ".png"
            if ext not in {".png", ".jpg", ".jpeg", ".webp", ".gif"}:
                ext = ".png"
            filename = f"{uuid.uuid4().hex}{ext}"
            file_bytes = await image_file.read()
            (config.UPLOADS_DIR / filename).write_bytes(file_bytes)
            uploaded_image_url = f"/uploads/{filename}"
    else:
        try:
            body = await request.json()
        except Exception:
            return JSONResponse({"message": "Invalid JSON body"}, status_code=400)
        resume_id = body.get("resumeId")
        raw_resume_data = body.get("resumeData", body)

    if not isinstance(resume_id, str) or not resume_id.strip():
        return JSONResponse({"message": "Valid resumeId is required"}, status_code=400)

    try:
        sanitized = sanitize_resume_update(raw_resume_data)
    except ValidationError as exc:
        return JSONResponse({"message": str(exc)}, status_code=400)

    if uploaded_image_url:
        personal_info = dict(sanitized.get("personal_info") or {})
        personal_info["image"] = uploaded_image_url
        sanitized["personal_info"] = personal_info

    updated = database.update_resume(
        resume_id=resume_id.strip(),
        user_id=user["_id"],
        updates=sanitized,
        db_path=config.DB_PATH,
    )
    if updated is None:
        return JSONResponse({"message": "Resume not found"}, status_code=404)
    return JSONResponse({"message": "Saved successfully", "resume": updated}, status_code=200)


async def delete_resume(request: Request) -> JSONResponse:
    user = auth.get_authenticated_user(request)
    if user is None:
        return JSONResponse({"message": "Unauthorized"}, status_code=401)
    resume_id = request.path_params["resume_id"]
    deleted = database.delete_resume(resume_id, user_id=user["_id"], db_path=config.DB_PATH)
    if not deleted:
        return JSONResponse({"message": "Resume not found"}, status_code=404)
    return JSONResponse({"message": "Resume deleted successfully"}, status_code=200)


resume_routes = [
    Route("/api/resume", list_resumes, methods=["GET"]),
    Route("/api/resume/create", create_resume, methods=["POST"]),
    Route("/api/resume/duplicate/{resume_id}", duplicate_resume, methods=["POST"]),
    Route("/api/resume/update", update_resume, methods=["PUT"]),
    Route("/api/resume/delete/{resume_id}", delete_resume, methods=["DELETE"]),
    Route("/api/resume/public/{resume_id}", get_public_resume_by_id, methods=["GET"]),
    Route("/api/resume/{resume_id}", get_resume_by_id, methods=["GET"]),
]
