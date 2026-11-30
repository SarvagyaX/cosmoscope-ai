"""COSMOSCOPE AI FastAPI application entrypoint."""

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


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Ensure database tables exist on startup when running locally or in fresh containers."""
    Base.metadata.create_all(bind=engine)
    yield


settings = get_settings()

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
async def enforce_request_size_limit(request: Request, call_next):
    content_length = request.headers.get("content-length")
    if content_length is not None:
        try:
            if int(content_length) > settings.max_request_size_bytes:
                return JSONResponse(
                    status_code=413,
                    content={"detail": "Request payload exceeds maximum allowed size."},
                )
        except ValueError:
            pass
    return await call_next(request)


@app.exception_handler(Exception)
async def safe_exception_handler(request: Request, exc: Exception):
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
