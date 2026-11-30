"""Validation and sanitization for Resume Builder payloads."""

from __future__ import annotations

import re
from typing import Any

ALLOWED_TEMPLATES = {"classic", "modern", "minimal", "minimal-image"}
HEX_COLOR_RE = re.compile(r"^#[0-9A-Fa-f]{6}$")
EMAIL_RE = re.compile(r"^\S+@\S+\.\S+$")

FIELD_SETS: dict[str, set[str]] = {
    "personal_info": {"image", "full_name", "profession", "email", "phone", "location", "linkedin", "website"},
    "experience": {"company", "position", "start_date", "end_date", "description", "is_current"},
    "project": {"name", "type", "description"},
    "education": {"institution", "degree", "field", "gpa", "graduation_date"},
}

ALLOWED_TOP_LEVEL_FIELDS = {
    "title",
    "public",
    "template",
    "accent_color",
    "professional_summary",
    "skills",
    "personal_info",
    "experience",
    "project",
    "education",
}


class ValidationError(ValueError):
    """Raised when incoming resume or user data is invalid."""


def _sanitize_object(value: Any, allowed_fields: set[str], label: str) -> dict[str, Any]:
    if not isinstance(value, dict):
        raise ValidationError(f"{label} must be an object.")
    cleaned: dict[str, Any] = {}
    for key, field_val in value.items():
        if key in allowed_fields and not key.startswith("$") and "." not in key:
            cleaned[key] = field_val
    return cleaned


def sanitize_resume_update(payload: Any) -> dict[str, Any]:
    """Validate and whitelist fields for a resume update request."""
    if not isinstance(payload, dict):
        raise ValidationError("Resume data must be a JSON object.")

    update: dict[str, Any] = {}
    for key, value in payload.items():
        if key not in ALLOWED_TOP_LEVEL_FIELDS or key.startswith("$") or "." in key:
            continue

        if key == "personal_info":
            update[key] = _sanitize_object(value, FIELD_SETS["personal_info"], "personal_info")
        elif key in ("experience", "project", "education"):
            if not isinstance(value, list):
                raise ValidationError(f"{key} must be an array.")
            update[key] = [
                _sanitize_object(item, FIELD_SETS[key], f"{key}[{idx}]")
                for idx, item in enumerate(value)
            ]
        elif key == "skills":
            if not isinstance(value, list) or any(not isinstance(s, str) for s in value):
                raise ValidationError("skills must be an array of strings.")
            update[key] = [s.strip() for s in value if s.strip()][:50]
        elif key == "template":
            if value not in ALLOWED_TEMPLATES:
                raise ValidationError(f"template must be one of {sorted(ALLOWED_TEMPLATES)}.")
            update[key] = value
        elif key == "accent_color":
            if not isinstance(value, str) or not HEX_COLOR_RE.match(value):
                raise ValidationError("accent_color must be a valid hex color (e.g. #4F46E5).")
            update[key] = value
        elif key == "public":
            update[key] = bool(value)
        elif key == "title":
            if not isinstance(value, str):
                raise ValidationError("title must be a string.")
            update[key] = value.strip()[:120] or "Untitled Resume"
        elif key == "professional_summary":
            if not isinstance(value, str):
                raise ValidationError("professional_summary must be a string.")
            update[key] = value[:5000]

    if not update:
        raise ValidationError("No supported resume fields were provided.")
    return update
