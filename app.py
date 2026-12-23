from pathlib import Path

from fastapi import FastAPI
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

ROOT = Path(__file__).resolve().parent
FRONTEND = ROOT / "frontend"

app = FastAPI(title="Kiosk", version="0.1.0")
app.mount("/assets", StaticFiles(directory=FRONTEND / "assets"), name="assets")


@app.get("/", include_in_schema=False)
async def canvas() -> FileResponse:
    return FileResponse(FRONTEND / "index.html")


@app.get("/api/v1/health")
async def health() -> dict[str, str]:
    return {"status": "ok", "application": "kiosk"}
