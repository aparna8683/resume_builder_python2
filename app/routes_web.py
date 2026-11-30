"""Server-rendered Jinja2 web routes and health endpoints."""

from __future__ import annotations

import json
import uuid
from pathlib import Path
from typing import Any

from starlette.requests import Request
from starlette.responses import HTMLResponse, JSONResponse, RedirectResponse, Response
from starlette.routing import Route
from starlette.templating import Jinja2Templates

from app import ai_service, auth, config, database
from app.pdf_import import PDFImportError, extract_resume_text
from app.validation import ALLOWED_TEMPLATES, EMAIL_RE, HEX_COLOR_RE

templates = Jinja2Templates(directory=str(config.BASE_DIR / "templates"))

TEMPLATE_OPTIONS = [
    {"id": "classic", "name": "Classic ATS"},
    {"id": "modern", "name": "Modern Accent"},
    {"id": "minimal", "name": "Minimalist"},
    {"id": "minimal-image", "name": "Executive Portrait"},
]

COLOR_OPTIONS = [
    {"name": "Indigo", "value": "#4F46E5"},
    {"name": "Royal Blue", "value": "#2563EB"},
    {"name": "Cyan Teal", "value": "#0D9488"},
    {"name": "Emerald", "value": "#059669"},
    {"name": "Amber", "value": "#D97706"},
    {"name": "Rose", "value": "#E11D48"},
    {"name": "Purple", "value": "#7C3AED"},
    {"name": "Slate", "value": "#475569"},
    {"name": "Charcoal", "value": "#1E293B"},
    {"name": "Crimson", "value": "#991B1B"},
]


async def health_check(_request: Request) -> JSONResponse:
    return JSONResponse({"status": "ok", "service": "resume-builder-python"}, status_code=200)


async def home_page(request: Request) -> HTMLResponse:
    user = auth.get_authenticated_user(request)
    return templates.TemplateResponse(
        request,
        "index.html",
        {"user": user, "templates_list": TEMPLATE_OPTIONS, "colors": COLOR_OPTIONS},
    )


async def auth_page(request: Request) -> Response:
    user = auth.get_authenticated_user(request)
    if user is not None:
        return RedirectResponse("/dashboard", status_code=303)

    mode = request.query_params.get("mode", "login")
    error = ""

    if request.method == "POST":
        form = await request.form()
        action = str(form.get("action", "login"))
        mode = action
        email = str(form.get("email", "")).strip().lower()
        password = str(form.get("password", ""))

        if action == "register":
            name = str(form.get("name", "")).strip()
            if not name or not EMAIL_RE.match(email) or not (8 <= len(password) <= 128):
                error = "Enter a valid name, email, and password (8-128 chars)."
            else:
                existing, _ = database.get_user_by_email(email, db_path=config.DB_PATH)
                if existing is not None:
                    error = "An account with this email already exists."
                else:
                    created = database.create_user(
                        name=name,
                        email=email,
                        password_hash=auth.hash_password(password),
                        db_path=config.DB_PATH,
                    )
                    resp = RedirectResponse("/dashboard", status_code=303)
                    auth.set_session_cookie(resp, created, remember_me=True)
                    return resp
        else:
            existing, pw_hash = database.get_user_by_email(email, db_path=config.DB_PATH)
            if existing is None or pw_hash is None or not auth.verify_password(password, pw_hash):
                error = "Invalid email or password."
            else:
                resp = RedirectResponse("/dashboard", status_code=303)
                auth.set_session_cookie(resp, existing, remember_me=True)
                return resp

    return templates.TemplateResponse(
        request,
        "auth.html",
        {"user": None, "mode": mode, "error": error},
    )


async def logout_page(_request: Request) -> RedirectResponse:
    resp = RedirectResponse("/", status_code=303)
    auth.clear_session_cookie(resp)
    return resp


async def dashboard_page(request: Request) -> Response:
    user = auth.get_authenticated_user(request)
    if user is None:
        return RedirectResponse("/login", status_code=303)

    message = request.query_params.get("msg", "")
    message_type = "info"
    if request.method == "POST":
        form = await request.form()
        action = str(form.get("action", ""))
        if action == "create":
            title = str(form.get("title", "")).strip()[:120] or "Untitled Resume"
            resume = database.create_resume(user["_id"], title=title, db_path=config.DB_PATH)
            return RedirectResponse(f"/builder/{resume['_id']}", status_code=303)

        if action == "upload":
            title = str(form.get("title", "")).strip()[:120] or "Imported Resume"
            resume_text = str(form.get("resume_text", "")).strip()
            pdf_file = form.get("resume_pdf")

            if pdf_file is not None and hasattr(pdf_file, "read") and getattr(pdf_file, "filename", ""):
                try:
                    pdf_bytes = await pdf_file.read()
                    resume_text = extract_resume_text(str(pdf_file.filename), pdf_bytes)
                except PDFImportError as exc:
                    message = str(exc)
                    message_type = "error"
                except Exception:
                    message = "The PDF upload could not be processed. Please try again."
                    message_type = "error"

            if resume_text and not message:
                parsed = await ai_service.parse_resume_text(resume_text[:30000])
                resume = database.create_resume(
                    user["_id"],
                    title=title,
                    initial_data=parsed,
                    db_path=config.DB_PATH,
                )
                return RedirectResponse(f"/builder/{resume['_id']}", status_code=303)
            if not message:
                message = "Choose a PDF file or paste resume text to import."
                message_type = "error"

        elif action == "duplicate":
            resume_id = str(form.get("resume_id", ""))
            duplicate = database.duplicate_resume(resume_id, user["_id"], db_path=config.DB_PATH)
            message = "Resume duplicated." if duplicate else "Resume not found."
            return RedirectResponse(f"/dashboard?msg={message.replace(' ', '+')}", status_code=303)

        elif action == "delete":
            resume_id = str(form.get("resume_id", ""))
            deleted = database.delete_resume(resume_id, user["_id"], db_path=config.DB_PATH)
            message = "Resume deleted." if deleted else "Resume not found."
            return RedirectResponse(f"/dashboard?msg={message.replace(' ', '+')}", status_code=303)

    resumes = database.list_user_resumes(user["_id"], db_path=config.DB_PATH)
    return templates.TemplateResponse(
        request,
        "dashboard.html",
        {"user": user, "resumes": resumes, "message": message, "message_type": message_type},
    )


def _collect_indexed_entries(form: Any, prefix: str, fields: list[str]) -> list[dict[str, Any]]:
    """Extract dynamic repeatable form rows (e.g., exp_company_0, exp_company_1)."""
    indices: set[int] = set()
    for key in form.keys():
        if key.startswith(f"{prefix}_"):
            parts = key.rsplit("_", 1)
            if len(parts) == 2 and parts[1].isdigit():
                indices.add(int(parts[1]))

    items: list[dict[str, Any]] = []
    for idx in sorted(indices):
        if form.get(f"{prefix}_remove_{idx}") == "1":
            continue
        entry: dict[str, Any] = {}
        has_content = False
        for field in fields:
            val = form.get(f"{prefix}_{field}_{idx}", "")
            if field == "is_current":
                entry[field] = val == "on" or val == "1"
            else:
                text = str(val).strip()
                entry[field] = text
                if text:
                    has_content = True
        if has_content:
            items.append(entry)
    return items


async def builder_page(request: Request) -> Response:
    user = auth.get_authenticated_user(request)
    if user is None:
        return RedirectResponse("/login", status_code=303)

    resume_id = request.path_params["resume_id"]
    resume = database.get_resume(resume_id, user_id=user["_id"], db_path=config.DB_PATH)
    if resume is None:
        return RedirectResponse("/dashboard?msg=Resume+not+found", status_code=303)

    status_msg = ""
    status_type = "info"
    if request.method == "POST":
        form = await request.form()
        action = str(form.get("action", "save"))

        title = str(form.get("title", resume["title"])).strip()[:120] or "Untitled Resume"
        template = str(form.get("template", resume["template"]))
        if template not in ALLOWED_TEMPLATES:
            template = "classic"
        accent_color = str(form.get("accent_color", resume["accent_color"])).strip()
        if not HEX_COLOR_RE.match(accent_color):
            accent_color = "#4F46E5"
        is_public = form.get("public") == "on" or form.get("public") == "1"

        personal_info = {
            "image": resume["personal_info"].get("image", ""),
            "full_name": str(form.get("full_name", "")).strip(),
            "profession": str(form.get("profession", "")).strip(),
            "email": str(form.get("email", "")).strip(),
            "phone": str(form.get("phone", "")).strip(),
            "location": str(form.get("location", "")).strip(),
            "linkedin": str(form.get("linkedin", "")).strip(),
            "website": str(form.get("website", "")).strip(),
        }

        image_file = form.get("image")
        if image_file is not None and hasattr(image_file, "read") and getattr(image_file, "filename", ""):
            image_bytes = await image_file.read()
            if len(image_bytes) > 5 * 1024 * 1024:
                status_msg = "Profile images must be 5 MB or smaller."
                status_type = "error"
            elif not image_bytes.startswith((b"\x89PNG\r\n\x1a\n", b"\xff\xd8\xff", b"RIFF")):
                status_msg = "Please upload a valid PNG, JPEG, or WEBP image."
                status_type = "error"
            else:
                config.UPLOADS_DIR.mkdir(parents=True, exist_ok=True)
                ext = Path(image_file.filename).suffix.lower() or ".png"
                if ext not in {".png", ".jpg", ".jpeg", ".webp"}:
                    ext = ".png"
                filename = f"{uuid.uuid4().hex}{ext}"
                (config.UPLOADS_DIR / filename).write_bytes(image_bytes)
                personal_info["image"] = f"/uploads/{filename}"

        summary = str(form.get("professional_summary", "")).strip()
        skills_raw = str(form.get("skills_text", ""))
        skills = [s.strip() for s in skills_raw.split(",") if s.strip()]

        experience = _collect_indexed_entries(
            form,
            "exp",
            ["company", "position", "start_date", "end_date", "description", "is_current"],
        )
        education = _collect_indexed_entries(
            form,
            "edu",
            ["institution", "degree", "field", "gpa", "graduation_date"],
        )
        projects = _collect_indexed_entries(form, "proj", ["name", "type", "description"])

        if action == "add_experience":
            experience.append({"company": "", "position": "", "start_date": "", "end_date": "", "description": "", "is_current": False})
            status_msg = "Added blank experience row."
        elif action == "add_education":
            education.append({"institution": "", "degree": "", "field": "", "gpa": "", "graduation_date": ""})
            status_msg = "Added blank education row."
        elif action == "add_project":
            projects.append({"name": "", "type": "", "description": ""})
            status_msg = "Added blank project row."
        elif action == "enhance_summary":
            if summary:
                summary = await ai_service.enhance_summary(summary)
                status_msg = "Professional summary enhanced."
            else:
                status_msg = "Write a draft summary first before enhancing."
                status_type = "error"
        elif action.startswith("enhance_exp_"):
            idx_str = action.removeprefix("enhance_exp_")
            if idx_str.isdigit():
                idx = int(idx_str)
                if 0 <= idx < len(experience) and experience[idx]["description"]:
                    experience[idx]["description"] = await ai_service.enhance_job_description(
                        experience[idx]["description"],
                        position=experience[idx]["position"],
                        company=experience[idx]["company"],
                    )
                    status_msg = f"Enhanced job description #{idx + 1}."
                else:
                    status_msg = "Add responsibility text before enhancing."
                    status_type = "error"
        else:
            status_msg = "Resume saved."

        resume = database.update_resume(
            resume_id=resume_id,
            user_id=user["_id"],
            updates={
                "title": title,
                "template": template,
                "accent_color": accent_color,
                "public": is_public,
                "personal_info": personal_info,
                "professional_summary": summary,
                "skills": skills,
                "experience": experience,
                "education": education,
                "project": projects,
            },
            db_path=config.DB_PATH,
        ) or resume

    return templates.TemplateResponse(
        request,
        "builder.html",
        {
            "user": user,
            "resume": resume,
            "templates_list": TEMPLATE_OPTIONS,
            "colors": COLOR_OPTIONS,
            "status_msg": status_msg,
            "status_type": status_type,
        },
    )


async def preview_page(request: Request) -> Response:
    resume_id = request.path_params["resume_id"]
    user = auth.get_authenticated_user(request)

    resume = database.get_resume(resume_id, public_only=True, db_path=config.DB_PATH)
    if resume is None and user is not None:
        resume = database.get_resume(resume_id, user_id=user["_id"], db_path=config.DB_PATH)

    if resume is None:
        return templates.TemplateResponse(
            request,
            "preview.html",
            {"user": user, "resume": None},
            status_code=404,
        )

    return templates.TemplateResponse(
        request,
        "preview.html",
        {"user": user, "resume": resume},
    )


web_routes = [
    Route("/health", health_check, methods=["GET"]),
    Route("/", home_page, methods=["GET"]),
    Route("/login", auth_page, methods=["GET", "POST"]),
    Route("/register", auth_page, methods=["GET", "POST"]),
    Route("/logout", logout_page, methods=["GET", "POST"]),
    Route("/dashboard", dashboard_page, methods=["GET", "POST"]),
    Route("/builder/{resume_id}", builder_page, methods=["GET", "POST"]),
    Route("/preview/{resume_id}", preview_page, methods=["GET"]),
]
