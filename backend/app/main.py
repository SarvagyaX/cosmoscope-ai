"""COSMOSCOPE AI FastAPI application entrypoint."""

import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.api import (
    auth,
    exoplanets,
    gravitational_waves,
    physics,
    research,
    stars,
    system,
)
from app.config import get_settings
from app.database import Base, engine
from app.models import entities  # noqa: F401

settings = get_settings()

logging.basicConfig(
    level=getattr(logging, settings.log_level.upper(), logging.INFO),
    format="%(asctime)s %(levelname)s [%(name)s] %(message)s",
)
logger = logging.getLogger("cosmoscope.api")


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Initialize tables for local dev/SQLite and validate production security defaults."""
    if (
        settings.environment.lower() == "production"
        and settings.jwt_secret_key == "dev-only-insecure-secret-override-via-env"
    ):
        logger.critical("JWT_SECRET_KEY is using the insecure development default in production!")
    if settings.database_url.startswith("sqlite"):
        Base.metadata.create_all(bind=engine)
    else:
        # In PostgreSQL deployments, Alembic manages migrations, while checkfirst create_all
        # provides safe bootstrap if invoked directly without pre-running alembic.
        Base.metadata.create_all(bind=engine)
    logger.info(
        "COSMOSCOPE AI started (env=%s, ai_mode=%s)",
        settings.environment,
        "gemini" if settings.gemini_enabled else "deterministic_fallback",
    )
    yield


app = FastAPI(
    title="COSMOSCOPE AI API",
    description="Astrophysics exploration, deterministic physics engine, and LangGraph research API.",
    version="1.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins_list,
    allow_credentials=True,
    allow_methods=["GET", "POST", "PUT", "DELETE", "OPTIONS"],
    allow_headers=["Authorization", "Content-Type"],
)


@app.middleware("http")
async def security_and_size_middleware(request: Request, call_next):
    content_length = request.headers.get("content-length")
    if content_length is not None:
        try:
            if int(content_length) > settings.max_request_size_bytes:
                return JSONResponse(
                    status_code=413,
                    content={"detail": "Request payload exceeds maximum allowed size."},
                )
        except ValueError:
            return JSONResponse(
                status_code=400,
                content={"detail": "Invalid Content-Length header."},
            )
    response = await call_next(request)
    response.headers.setdefault("X-Content-Type-Options", "nosniff")
    response.headers.setdefault("X-Frame-Options", "DENY")
    response.headers.setdefault("Referrer-Policy", "strict-origin-when-cross-origin")
    return response


@app.exception_handler(Exception)
async def safe_exception_handler(request: Request, exc: Exception):
    logger.exception("Unhandled exception on %s %s", request.method, request.url.path)
    return JSONResponse(
        status_code=500,
        content={"detail": "An internal server error occurred while processing the request."},
    )


app.include_router(system.router)
app.include_router(auth.router)
app.include_router(exoplanets.router)
app.include_router(gravitational_waves.router)
app.include_router(stars.router)
app.include_router(physics.router)
app.include_router(research.router)
