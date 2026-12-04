from fastapi import FastAPI

from app.routers.animals import router as animals_router

app = FastAPI(title="Pawradise API", version="0.2.0")
app.include_router(animals_router)


@app.get("/api/health", tags=["Health"])
def health() -> dict[str, str]:
    return {"status": "ok"}