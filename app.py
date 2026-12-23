import os
from pathlib import Path

from dotenv import load_dotenv
from fastapi import FastAPI
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from starlette.middleware.sessions import SessionMiddleware

ROOT = Path(__file__).resolve().parent
FRONTEND = ROOT / "frontend"
load_dotenv(ROOT / ".env")

from backend.integrations.google import router as google_router
from backend.integrations.news import router as news_router

app = FastAPI(title="Kiosk", version="0.2.0")
app.add_middleware(
    SessionMiddleware,
    secret_key=os.getenv("KIOSK_SESSION_SECRET", "local-development-secret-change-me"),
    same_site="lax",
    https_only=os.getenv("KIOSK_COOKIE_HTTPS_ONLY", "false").lower() == "true",
)
app.include_router(google_router)
app.include_router(news_router)
app.mount("/assets", StaticFiles(directory=FRONTEND / "assets"), name="assets")


@app.get("/", include_in_schema=False)
async def canvas() -> FileResponse:
    return FileResponse(FRONTEND / "index.html")


@app.get("/setup", include_in_schema=False)
async def setup() -> FileResponse:
    return FileResponse(FRONTEND / "setup.html")


@app.get("/api/v1/health")
async def health() -> dict[str, str]:
    return {"status": "ok", "application": "kiosk", "version": "0.2.0"}
