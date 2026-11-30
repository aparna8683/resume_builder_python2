"""AI enhancement and resume upload parsing API routes (/api/ai/*)."""

from __future__ import annotations

from starlette.requests import Request
from starlette.responses import JSONResponse
from starlette.routing import Route

from app import ai_service, auth, config, database


async def enhance_pro_sum(request: Request) -> JSONResponse:
    user = auth.get_authenticated_user(request)
    if user is None:
        return JSONResponse({"message": "Unauthorized"}, status_code=401)
    try:
        body = await request.json()
    except Exception:
        body = {}
    user_content = body.get("userContent", "")
    if not isinstance(user_content, str) or not user_content.strip():
        return JSONResponse({"message": "Summary text is required"}, status_code=400)
    if len(user_content) > 5000:
        return JSONResponse({"message": "Summary text must be 5,000 characters or fewer."}, status_code=413)

    enhanced = await ai_service.enhance_summary(user_content)
    return JSONResponse({"enhancedContent": enhanced}, status_code=200)


async def enhance_job_desc(request: Request) -> JSONResponse:
    user = auth.get_authenticated_user(request)
    if user is None:
        return JSONResponse({"message": "Unauthorized"}, status_code=401)
    try:
        body = await request.json()
    except Exception:
        body = {}
    user_content = body.get("userContent", "")
    if not isinstance(user_content, str) or not user_content.strip():
        return JSONResponse({"message": "Job description is required"}, status_code=400)
    if len(user_content) > 8000:
        return JSONResponse({"message": "Job description must be 8,000 characters or fewer."}, status_code=413)

    position = body.get("position", "") if isinstance(body.get("position"), str) else ""
    company = body.get("company", "") if isinstance(body.get("company"), str) else ""
    enhanced = await ai_service.enhance_job_description(user_content, position=position, company=company)
    return JSONResponse({"enhancedContent": enhanced}, status_code=200)


async def upload_resume(request: Request) -> JSONResponse:
    user = auth.get_authenticated_user(request)
    if user is None:
        return JSONResponse({"message": "Unauthorized"}, status_code=401)
    try:
        body = await request.json()
    except Exception:
        body = {}

    title = body.get("title", "")
    resume_text = body.get("resumeText", "")
    if not isinstance(title, str) or not title.strip() or not isinstance(resume_text, str) or not resume_text.strip():
        return JSONResponse({"message": "Title and resume content are required"}, status_code=400)
    if len(resume_text) > 30000:
        return JSONResponse({"message": "Extracted resume text must be 30,000 characters or fewer."}, status_code=413)

    parsed = await ai_service.parse_resume_text(resume_text)
    resume = database.create_resume(
        user_id=user["_id"],
        title=title.strip()[:120],
        initial_data=parsed,
        db_path=config.DB_PATH,
    )
    return JSONResponse({"resumeId": resume["_id"], "resume": resume}, status_code=201)


ai_routes = [
    Route("/api/ai/enhance-pro-sum", enhance_pro_sum, methods=["POST"]),
    Route("/api/ai/enhance-job-desc", enhance_job_desc, methods=["POST"]),
    Route("/api/ai/upload-resume", upload_resume, methods=["POST"]),
]
