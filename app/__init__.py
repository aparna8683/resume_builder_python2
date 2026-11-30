"""Starlette ASGI application factory for Resume Builder Python."""

from __future__ import annotations

from contextlib import asynccontextmanager
from typing import AsyncIterator

from starlette.applications import Starlette
from starlette.middleware.cors import CORSMiddleware
from starlette.routing import Mount
from starlette.staticfiles import StaticFiles

from app import config, database
from app.routes_ai import ai_routes
from app.routes_resumes import resume_routes
from app.routes_users import user_routes
from app.routes_web import web_routes


@asynccontextmanager
async def lifespan(_app: Starlette) -> AsyncIterator[None]:
    """Ensure SQLite database and upload directory exist on startup."""
    config.UPLOADS_DIR.mkdir(parents=True, exist_ok=True)
    database.init_db(config.DB_PATH)
    yield


def create_app() -> Starlette:
    """Create and configure the Starlette ASGI application."""
    config.UPLOADS_DIR.mkdir(parents=True, exist_ok=True)
    database.init_db(config.DB_PATH)

    routes = [
        *web_routes,
        *user_routes,
        *resume_routes,
        *ai_routes,
        Mount("/static", StaticFiles(directory=str(config.BASE_DIR / "static")), name="static"),
        Mount("/uploads", StaticFiles(directory=str(config.UPLOADS_DIR)), name="uploads"),
    ]

    app = Starlette(debug=(config.APP_ENV != "production"), routes=routes, lifespan=lifespan)
    app.add_middleware(
        CORSMiddleware,
        allow_origins=["*"],
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )
    return app
