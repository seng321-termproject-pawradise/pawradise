from fastapi import FastAPI

from app.core.errors import register_error_handlers
from app.routers import admin_shelter, animals, applications, auth, handover, status_history

app = FastAPI(title="Pawradise API", version="0.2.0")
app.include_router(auth.router)
app.include_router(admin_shelter.router)
app.include_router(animals.router)
app.include_router(applications.router)
app.include_router(status_history.router)
app.include_router(handover.router)
register_error_handlers(app)


@app.get("/api/health", tags=["Health"])
def health() -> dict[str, str]:
    return {"status": "ok"}
