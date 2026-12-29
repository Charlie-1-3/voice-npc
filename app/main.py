from fastapi import FastAPI

app = FastAPI(title="voice-npc")


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}