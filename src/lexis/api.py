from fastapi import FastAPI, HTTPException

from lexis.db import check_db

app = FastAPI(title="Lexis")


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@app.get("/ready")
def ready() -> dict[str, str]:
    if not check_db():
        raise HTTPException(status_code=503, detail="database unavailable")
    return {"status": "ready"}