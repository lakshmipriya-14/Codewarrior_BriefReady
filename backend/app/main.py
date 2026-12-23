"""FastAPI entry point for the BriefReady backend."""

from __future__ import annotations

import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.api import assistant, brief, conversation, project, requirements, tech_stack
from app.config import get_settings
from app.database import init_db
from app.services.llm_service import llm_service

settings = get_settings()
logging.basicConfig(level=getattr(logging, settings.log_level.upper(), logging.INFO))
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(_app: FastAPI):
    init_db()
    logger.info(
        "BriefReady API started | db=%s | gemini_configured=%s",
        settings.database_url.split("@")[-1],
        settings.is_gemini_configured,
    )
    yield


app = FastAPI(
    title="BriefReady API",
    description=(
        "Adaptive project requirement discovery API powered by FastAPI, LangGraph, "
        "Google Gemini, and SQLAlchemy (MySQL/SQLite)."
    ),
    version="1.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origin_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.exception_handler(Exception)
async def global_exception_handler(_request: Request, exc: Exception):
    logger.exception("Unhandled server error: %s", exc)
    return JSONResponse(
        status_code=500,
        content={"detail": "An unexpected server error occurred. Please try again."},
    )


@app.get("/api/health", tags=["Health"])
def health_check():
    """Return service health and active AI engine mode without exposing credentials."""
    return {
        "status": "ok",
        "service": "BriefReady API",
        "ai_mode": "gemini" if llm_service.is_available else "fallback",
        "gemini_model": settings.gemini_model if llm_service.is_available else None,
        "database_dialect": settings.database_url.split("://")[0].split("+")[0],
    }


app.include_router(project.router, prefix="/api")
app.include_router(conversation.router, prefix="/api")
app.include_router(requirements.router, prefix="/api")
app.include_router(brief.router, prefix="/api")
app.include_router(tech_stack.router, prefix="/api")
app.include_router(assistant.router, prefix="/api")
