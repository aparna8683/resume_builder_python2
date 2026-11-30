"""Local development entrypoint for Resume Builder Python."""

from __future__ import annotations

import uvicorn

from app import config, create_app

app = create_app()

if __name__ == "__main__":
    uvicorn.run("main:app", host=config.HOST, port=config.PORT, reload=(config.APP_ENV != "production"))
