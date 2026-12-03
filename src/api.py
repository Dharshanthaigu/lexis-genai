from fastapi import FastAPI

app = FastAPI(title="Lexis")


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}