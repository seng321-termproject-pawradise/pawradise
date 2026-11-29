from fastapi import FastAPI

app = FastAPI(title="Pawradise API", version="0.2.0")
from app.core.errors import register_error_handlers

app = FastAPI(title="Pawradise API", version="0.2.0")
register_error_handlers(app)

@app.get("/api/health", tags=["Health"])
def health() -> dict[str, str]:
    return {"status": "ok"}