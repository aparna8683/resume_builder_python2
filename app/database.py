"""SQLite database initialization and data access helpers."""

from __future__ import annotations

import json
import sqlite3
import uuid
from contextlib import closing, contextmanager
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Iterator

from app.config import DB_PATH

DEFAULT_PERSONAL_INFO: dict[str, str] = {
    "image": "",
    "full_name": "",
    "profession": "",
    "email": "",
    "phone": "",
    "location": "",
    "linkedin": "",
    "website": "",
}


def utc_now_iso() -> str:
    """Return current UTC timestamp in ISO-8601 format."""
    return datetime.now(timezone.utc).isoformat()


def init_db(db_path: Path = DB_PATH) -> None:
    """Create database tables if they do not exist."""
    db_path.parent.mkdir(parents=True, exist_ok=True)
    with closing(sqlite3.connect(db_path)) as conn:
        conn.execute("PRAGMA foreign_keys = ON;")
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS users (
                id TEXT PRIMARY KEY,
                name TEXT NOT NULL,
                email TEXT NOT NULL UNIQUE,
                password_hash TEXT NOT NULL,
                auth_version INTEGER NOT NULL DEFAULT 0,
                created_at TEXT NOT NULL,
                updated_at TEXT NOT NULL
            );
            """
        )
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS resumes (
                id TEXT PRIMARY KEY,
                user_id TEXT NOT NULL,
                title TEXT NOT NULL DEFAULT 'Untitled Resume',
                is_public INTEGER NOT NULL DEFAULT 0,
                template TEXT NOT NULL DEFAULT 'classic',
                accent_color TEXT NOT NULL DEFAULT '#4F46E5',
                professional_summary TEXT NOT NULL DEFAULT '',
                skills_json TEXT NOT NULL DEFAULT '[]',
                personal_info_json TEXT NOT NULL DEFAULT '{}',
                experience_json TEXT NOT NULL DEFAULT '[]',
                project_json TEXT NOT NULL DEFAULT '[]',
                education_json TEXT NOT NULL DEFAULT '[]',
                created_at TEXT NOT NULL,
                updated_at TEXT NOT NULL,
                FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
            );
            """
        )
        conn.execute("CREATE INDEX IF NOT EXISTS idx_resumes_user_id ON resumes(user_id);")
        conn.commit()


@contextmanager
def get_conn(db_path: Path = DB_PATH) -> Iterator[sqlite3.Connection]:
    """Yield a SQLite connection configured with Row factory."""
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON;")
    try:
        yield conn
        conn.commit()
    finally:
        conn.close()


def _row_to_user(row: sqlite3.Row | None) -> dict[str, Any] | None:
    if row is None:
        return None
    return {
        "_id": row["id"],
        "name": row["name"],
        "email": row["email"],
        "authVersion": row["auth_version"],
        "createdAt": row["created_at"],
        "updatedAt": row["updated_at"],
    }


def _row_to_resume(row: sqlite3.Row | None) -> dict[str, Any] | None:
    if row is None:
        return None
    personal_info = {**DEFAULT_PERSONAL_INFO, **json.loads(row["personal_info_json"] or "{}")}
    return {
        "_id": row["id"],
        "userId": row["user_id"],
        "title": row["title"],
        "public": bool(row["is_public"]),
        "template": row["template"],
        "accent_color": row["accent_color"],
        "professional_summary": row["professional_summary"],
        "skills": json.loads(row["skills_json"] or "[]"),
        "personal_info": personal_info,
        "experience": json.loads(row["experience_json"] or "[]"),
        "project": json.loads(row["project_json"] or "[]"),
        "education": json.loads(row["education_json"] or "[]"),
        "createdAt": row["created_at"],
        "updatedAt": row["updated_at"],
    }


def create_user(name: str, email: str, password_hash: str, db_path: Path = DB_PATH) -> dict[str, Any]:
    now = utc_now_iso()
    user_id = uuid.uuid4().hex
    with get_conn(db_path) as conn:
        conn.execute(
            """
            INSERT INTO users (id, name, email, password_hash, auth_version, created_at, updated_at)
            VALUES (?, ?, ?, ?, 0, ?, ?)
            """,
            (user_id, name, email.lower(), password_hash, now, now),
        )
        row = conn.execute("SELECT * FROM users WHERE id = ?", (user_id,)).fetchone()
    user = _row_to_user(row)
    assert user is not None
    return user


def get_user_by_email(email: str, db_path: Path = DB_PATH) -> tuple[dict[str, Any] | None, str | None]:
    with get_conn(db_path) as conn:
        row = conn.execute("SELECT * FROM users WHERE email = ?", (email.lower(),)).fetchone()
    if row is None:
        return None, None
    return _row_to_user(row), row["password_hash"]


def get_user_by_id(user_id: str, db_path: Path = DB_PATH) -> dict[str, Any] | None:
    with get_conn(db_path) as conn:
        row = conn.execute("SELECT * FROM users WHERE id = ?", (user_id,)).fetchone()
    return _row_to_user(row)


def create_resume(
    user_id: str,
    title: str = "Untitled Resume",
    initial_data: dict[str, Any] | None = None,
    db_path: Path = DB_PATH,
) -> dict[str, Any]:
    now = utc_now_iso()
    resume_id = uuid.uuid4().hex
    data = initial_data or {}
    personal_info = {**DEFAULT_PERSONAL_INFO, **(data.get("personal_info") or {})}

    with get_conn(db_path) as conn:
        conn.execute(
            """
            INSERT INTO resumes (
                id, user_id, title, is_public, template, accent_color,
                professional_summary, skills_json, personal_info_json,
                experience_json, project_json, education_json,
                created_at, updated_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                resume_id,
                user_id,
                title or "Untitled Resume",
                1 if data.get("public") else 0,
                data.get("template") or "classic",
                data.get("accent_color") or "#4F46E5",
                data.get("professional_summary") or "",
                json.dumps(data.get("skills") or []),
                json.dumps(personal_info),
                json.dumps(data.get("experience") or []),
                json.dumps(data.get("project") or []),
                json.dumps(data.get("education") or []),
                now,
                now,
            ),
        )
        row = conn.execute("SELECT * FROM resumes WHERE id = ?", (resume_id,)).fetchone()
    resume = _row_to_resume(row)
    assert resume is not None
    return resume


def list_user_resumes(user_id: str, db_path: Path = DB_PATH) -> list[dict[str, Any]]:
    with get_conn(db_path) as conn:
        rows = conn.execute(
            "SELECT * FROM resumes WHERE user_id = ? ORDER BY updated_at DESC",
            (user_id,),
        ).fetchall()
    return [r for r in (_row_to_resume(row) for row in rows) if r is not None]


def get_resume(resume_id: str, user_id: str | None = None, public_only: bool = False, db_path: Path = DB_PATH) -> dict[str, Any] | None:
    query = "SELECT * FROM resumes WHERE id = ?"
    params: list[Any] = [resume_id]
    if user_id is not None:
        query += " AND user_id = ?"
        params.append(user_id)
    if public_only:
        query += " AND is_public = 1"

    with get_conn(db_path) as conn:
        row = conn.execute(query, params).fetchone()
    return _row_to_resume(row)


def update_resume(resume_id: str, user_id: str, updates: dict[str, Any], db_path: Path = DB_PATH) -> dict[str, Any] | None:
    existing = get_resume(resume_id, user_id=user_id, db_path=db_path)
    if existing is None:
        return None

    merged = {**existing, **updates}
    if "personal_info" in updates:
        merged["personal_info"] = {**existing["personal_info"], **updates["personal_info"]}

    now = utc_now_iso()
    with get_conn(db_path) as conn:
        conn.execute(
            """
            UPDATE resumes
            SET title = ?, is_public = ?, template = ?, accent_color = ?,
                professional_summary = ?, skills_json = ?, personal_info_json = ?,
                experience_json = ?, project_json = ?, education_json = ?, updated_at = ?
            WHERE id = ? AND user_id = ?
            """,
            (
                merged["title"],
                1 if merged["public"] else 0,
                merged["template"],
                merged["accent_color"],
                merged["professional_summary"],
                json.dumps(merged["skills"]),
                json.dumps(merged["personal_info"]),
                json.dumps(merged["experience"]),
                json.dumps(merged["project"]),
                json.dumps(merged["education"]),
                now,
                resume_id,
                user_id,
            ),
        )
    return get_resume(resume_id, user_id=user_id, db_path=db_path)


def duplicate_resume(resume_id: str, user_id: str, db_path: Path = DB_PATH) -> dict[str, Any] | None:
    existing = get_resume(resume_id, user_id=user_id, db_path=db_path)
    if existing is None:
        return None
    copy_data = {**existing, "public": False}
    return create_resume(
        user_id=user_id,
        title=f"{existing['title']} (Copy)",
        initial_data=copy_data,
        db_path=db_path,
    )


def delete_resume(resume_id: str, user_id: str, db_path: Path = DB_PATH) -> bool:
    with get_conn(db_path) as conn:
        cur = conn.execute("DELETE FROM resumes WHERE id = ? AND user_id = ?", (resume_id, user_id))
    return cur.rowcount > 0
