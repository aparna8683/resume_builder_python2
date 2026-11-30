"""AI resume enhancement and parsing with local deterministic Python fallbacks."""

from __future__ import annotations

import json
import re
from typing import Any

import httpx

from app import config

COMMON_SKILLS = [
    "JavaScript", "TypeScript", "Python", "Java", "C++", "React", "Node.js",
    "Express", "FastAPI", "Django", "Flask", "MongoDB", "SQL", "PostgreSQL",
    "SQLite", "HTML", "CSS", "Tailwind CSS", "Git", "GitHub", "Docker",
    "Kubernetes", "AWS", "Figma", "REST APIs", "GraphQL", "Redux", "Next.js",
    "Pandas", "NumPy", "Machine Learning",
]


def fallback_enhance_summary(text: str) -> str:
    """Normalize and polish a professional summary without inventing facts."""
    cleaned = re.sub(r"\s+", " ", text.strip())
    if not cleaned:
        return ""
    normalized = cleaned[0].upper() + cleaned[1:]
    return normalized if normalized.endswith((".", "!", "?")) else f"{normalized}."


def fallback_enhance_job_desc(text: str) -> str:
    """Convert raw responsibility lines into crisp action-verb bullets."""
    lines = [line.strip() for line in re.split(r"[\n\r•]+", text) if len(line.strip()) > 4]
    if not lines:
        return text.strip()
    verbs = ["Delivered", "Developed", "Implemented", "Collaborated on", "Improved", "Supported"]
    bullets: list[str] = []
    for idx, line in enumerate(lines):
        cleaned = re.sub(r"^(i\s+|we\s+|was\s+responsible\s+for\s+|worked\s+on\s+)", "", line, flags=re.IGNORECASE)
        formatted = cleaned[0].upper() + cleaned[1:] if cleaned else ""
        if formatted:
            bullets.append(f"• {verbs[idx % len(verbs)]} {formatted}")
    return "\n".join(bullets)


def fallback_extract_resume_data(text: str) -> dict[str, Any]:
    """Extract structured resume fields from plain resume text using regex heuristics."""
    result: dict[str, Any] = {
        "professional_summary": "",
        "skills": [],
        "personal_info": {
            "image": "",
            "full_name": "",
            "profession": "",
            "email": "",
            "phone": "",
            "location": "",
            "linkedin": "",
            "website": "",
        },
        "experience": [],
        "project": [],
        "education": [],
    }
    if not text.strip():
        return result

    email_match = re.search(r"([a-zA-Z0-9._-]+@[a-zA-Z0-9._-]+\.[a-zA-Z0-9_-]+)", text)
    if email_match:
        result["personal_info"]["email"] = email_match.group(1)

    phone_match = re.search(r"(?:\+?\d{1,3}[-.\s]?)?\(?\d{3,4}\)?[-.\s]?\d{3,4}[-.\s]?\d{3,4}", text)
    if phone_match:
        result["personal_info"]["phone"] = phone_match.group(0).strip()

    linkedin_match = re.search(r"(https?://(?:www\.)?linkedin\.com/in/[^\s]+)", text, flags=re.IGNORECASE)
    if linkedin_match:
        result["personal_info"]["linkedin"] = linkedin_match.group(1)

    website_match = re.search(r"(https?://(?!www\.linkedin\.com)[^\s]+)", text, flags=re.IGNORECASE)
    if website_match:
        result["personal_info"]["website"] = website_match.group(1)

    lowered = text.lower()
    result["skills"] = [skill for skill in COMMON_SKILLS if skill.lower() in lowered]

    lines = [line.strip() for line in text.splitlines() if line.strip()]
    if lines and len(lines[0]) < 80 and "@" not in lines[0]:
        result["personal_info"]["full_name"] = lines[0]
    if len(lines) > 1 and len(lines[1]) < 100 and "@" not in lines[1]:
        result["personal_info"]["profession"] = lines[1]

    result["professional_summary"] = " ".join(lines[:5])[:1000]
    return result


async def _call_llm(system_prompt: str, user_prompt: str) -> str | None:
    """Call an OpenAI-compatible chat completions endpoint if an API key is configured."""
    if not config.OPENAI_API_KEY:
        return None
    url = f"{config.OPENAI_BASE_URL}/chat/completions"
    headers = {
        "Authorization": f"Bearer {config.OPENAI_API_KEY}",
        "Content-Type": "application/json",
    }
    payload = {
        "model": config.OPENAI_MODEL,
        "messages": [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt},
        ],
    }
    try:
        async with httpx.AsyncClient(timeout=20.0) as client:
            resp = await client.post(url, headers=headers, json=payload)
            resp.raise_for_status()
            data = resp.json()
        return data.get("choices", [{}])[0].get("message", {}).get("content", "").strip() or None
    except Exception:
        return None


async def enhance_summary(user_content: str) -> str:
    """Enhance a professional summary using AI or local fallback."""
    system_prompt = (
        "You are a professional resume writer. Rewrite the user's summary using only facts "
        "supplied by the user. Never invent employers, skills, numbers, or achievements. "
        "Return one concise ATS-friendly paragraph of 3-4 sentences."
    )
    ai_text = await _call_llm(system_prompt, user_content.strip())
    return ai_text or fallback_enhance_summary(user_content)


async def enhance_job_description(user_content: str, position: str = "", company: str = "") -> str:
    """Enhance a job description into achievement bullets using AI or local fallback."""
    context = " at ".join(part.strip() for part in (position, company) if part and part.strip())
    prompt = f"Role context: {context}\n\n{user_content.strip()}" if context else user_content.strip()
    system_prompt = (
        "You are an executive resume coach. Rewrite the supplied responsibilities into 3-5 concise, "
        "achievement-focused bullets. Preserve facts exactly without inventing metrics or tools. "
        "Return only bullets."
    )
    ai_text = await _call_llm(system_prompt, prompt)
    return ai_text or fallback_enhance_job_desc(user_content)


async def parse_resume_text(resume_text: str) -> dict[str, Any]:
    """Parse raw resume text into structured JSON fields using AI or regex fallback."""
    system_prompt = (
        "You are a resume parsing engine. Extract only facts present in the supplied resume text. "
        "Return strictly valid JSON with keys: professional_summary, skills, personal_info, "
        "experience, project, education."
    )
    ai_text = await _call_llm(system_prompt, resume_text.strip())
    if ai_text:
        cleaned = re.sub(r"^```(?:json)?|```$", "", ai_text.strip(), flags=re.MULTILINE).strip()
        try:
            parsed = json.loads(cleaned)
            if isinstance(parsed, dict):
                return parsed
        except json.JSONDecodeError:
            pass
    return fallback_extract_resume_data(resume_text)
