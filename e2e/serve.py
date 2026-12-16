"""Serve the built SPA and the real API on one local origin for Playwright."""

import os
import secrets
import sys
from pathlib import Path
from tempfile import TemporaryDirectory

import uvicorn
from fastapi import HTTPException
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

ROOT = Path(__file__).resolve().parents[1]
DIST = ROOT / "frontend" / "dist"


def main():
    sys.path.insert(0, str(ROOT / "backend"))
    with TemporaryDirectory() as temp:
        # Settings are read at import time. Never use a developer's database.
        os.environ["DATABASE_URL"] = "sqlite:///" + (Path(temp) / "test.db").as_posix()
        os.environ["JWT_SECRET"] = secrets.token_hex(32)
        from app.core.database import Base, SessionLocal, engine
        from app.main import app
        from app.seed import seed_admin

        Base.metadata.create_all(engine)
        with SessionLocal() as session:
            seed_admin(session, "admin@example.com", os.environ["E2E_PASSWORD"])

        app.mount("/assets", StaticFiles(directory=DIST / "assets"))

        @app.get("/dog.svg")
        def dog_image():
            return FileResponse(Path(__file__).with_name("dog.svg"))

        @app.get("/{path:path}")
        def spa(path: str):
            if path.startswith("api/"):
                raise HTTPException(404)
            return FileResponse(DIST / "index.html")

        try:
            uvicorn.run(app, host="127.0.0.1", port=18765, log_level="warning")
        finally:
            engine.dispose()


if __name__ == "__main__":
    main()
