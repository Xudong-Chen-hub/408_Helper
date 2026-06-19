"""
RAG-DocTalk — FastAPI application entry point.
"""
import os
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from app.config import settings
from app.db.sqlite import init_db

app = FastAPI(
    title=settings.APP_NAME,
    description="RAG-based intelligent document Q&A system",
    version="0.2.0",
)

# CORS — allow frontend dev server on common ports
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173",
        "http://localhost:5174",
        "http://localhost:5175",
        "http://127.0.0.1:5173",
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.on_event("startup")
def on_startup():
    """Initialize database tables on app start."""
    init_db()


# ── Register API routers ──
from app.api.documents import router as documents_router          # noqa: E402
from app.api.conversations import router as conversations_router  # noqa: E402
from app.api.chat import router as chat_router                    # noqa: E402
from app.api.studio import router as studio_router                # noqa: E402
from app.api.auth import router as auth_router                    # noqa: E402

app.include_router(auth_router)
app.include_router(documents_router)
app.include_router(conversations_router)
app.include_router(chat_router)
app.include_router(studio_router)

# Serve generated static files (audio .mp3, etc.)
_static_dir = os.path.join(os.path.dirname(__file__), "..", "static")
if os.path.isdir(_static_dir):
    app.mount("/static", StaticFiles(directory=_static_dir), name="static")


@app.get("/api/health")
async def health_check():
    return {"status": "ok", "app": settings.APP_NAME, "version": "0.2.0"}
