from fastapi import FastAPI

from app.core.errors import register_error_handlers
from app.routers import auth

app = FastAPI(title="Pawradise API", version="0.2.0")
app.include_router(auth.router)
register_error_handlers(app)

@app.get("/api/health", tags=["Health"])
def health() -> dict[str, str]:
    return {"status": "ok"}