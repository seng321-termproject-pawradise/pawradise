from fastapi import FastAPI

app = FastAPI(title="Pawradise API", version="0.2.0")


@app.get("/api/health", tags=["Health"])
def health() -> dict[str, str]:
    return {"status": "ok"}