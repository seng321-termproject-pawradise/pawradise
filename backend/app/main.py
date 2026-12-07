from fastapi import FastAPI

from app.core.errors import register_error_handlers
from app.routers import admin_shelter, admin_user, applications, auth

app = FastAPI(title="Pawradise API", version="0.2.0")
app.include_router(auth.router)
app.include_router(admin_user.router)
app.include_router(admin_shelter.router)
app.include_router(applications.router)
register_error_handlers(app)


@app.get("/api/health", tags=["Health"])
def health() -> dict[str, str]:
    return {"status": "ok"}
