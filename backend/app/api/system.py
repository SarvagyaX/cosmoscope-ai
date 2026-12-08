"""System health and live archive status endpoints."""

from datetime import datetime, timezone

import httpx
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.config import get_settings
from app.database import get_db
from app.schemas.system import HealthResponse, IntegrationStatus, SystemStatusResponse
from app.utils.http import get_with_retry

router = APIRouter(tags=["System"])


def _now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


async def _probe_url(url: str, timeout: float, expect_non_html: bool = False) -> tuple[str, str]:
    try:
        async with httpx.AsyncClient(timeout=min(timeout, 5.0), follow_redirects=True) as client:
            resp = await get_with_retry(client, url, retries=1)
            ct = resp.headers.get("content-type", "").lower()
            if expect_non_html and "text/html" in ct:
                return "fallback", "Endpoint returned HTML portal instead of TAP response; demonstration dataset active"
            if resp.status_code < 400:
                return "online", f"HTTP {resp.status_code}"
            return "degraded", f"HTTP {resp.status_code}"
    except Exception as exc:
        return "fallback", f"Unreachable ({type(exc).__name__}); cached reference active"


@router.get("/api/health", response_model=HealthResponse)
def health_check() -> HealthResponse:
    settings = get_settings()
    return HealthResponse(
        status="ok",
        app_name=settings.app_name,
        environment=settings.environment,
        timestamp=_now_iso(),
    )


@router.get("/api/ready", response_model=HealthResponse)
def readiness_check(db: Session = Depends(get_db)) -> HealthResponse:
    settings = get_settings()
    try:
        db.execute(text("SELECT 1"))
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Database connectivity check failed.",
        ) from exc
    return HealthResponse(
        status="ready",
        app_name=settings.app_name,
        environment=settings.environment,
        timestamp=_now_iso(),
    )


@router.get("/api/system/status", response_model=SystemStatusResponse)
async def system_status(db: Session = Depends(get_db)) -> SystemStatusResponse:
    settings = get_settings()
    now = _now_iso()

    db_status = "connected"
    db_dialect = db.bind.dialect.name if db.bind is not None else "unknown"
    try:
        db.execute(text("SELECT 1"))
    except Exception:
        db_status = "error"

    nasa_st, nasa_detail = await _probe_url(
        f"{settings.nasa_tap_url}?query=SELECT+TOP+1+pl_name+FROM+pscomppars&format=json",
        settings.external_api_timeout_seconds,
    )
    gw_st, gw_detail = await _probe_url(
        f"{settings.gwosc_api_url.rstrip('/')}/GWTC",
        settings.external_api_timeout_seconds,
    )
    gaia_st, gaia_detail = await _probe_url(
        "https://gea.esac.esa.int/tap-server/tap/availability",
        settings.external_api_timeout_seconds,
        expect_non_html=True,
    )
    if gaia_st != "online" and settings.gaia_mirror_tap_url:
        mirror_st, mirror_detail = await _probe_url(
            f"{settings.gaia_mirror_tap_url}?REQUEST=doQuery&LANG=ADQL&FORMAT=json&QUERY=SELECT+TOP+1+source_id+FROM+gaiadr3.gaia_source",
            settings.external_api_timeout_seconds,
            expect_non_html=True,
        )
        if mirror_st == "online":
            gaia_st = "online"
            gaia_detail = f"ARI-Gaia DR3 Mirror ({mirror_detail})"

    integrations = [
        IntegrationStatus(
            name="NASA Exoplanet Archive (TAP)",
            status=nasa_st,
            mode="live" if nasa_st == "online" else "cached_reference",
            detail=nasa_detail,
            last_checked=now,
        ),
        IntegrationStatus(
            name="GWOSC Gravitational Wave API",
            status=gw_st,
            mode="live" if gw_st == "online" else "cached_reference",
            detail=gw_detail,
            last_checked=now,
        ),
        IntegrationStatus(
            name="ESA Gaia DR3 TAP",
            status=gaia_st,
            mode="live" if gaia_st == "online" else "demonstration_fallback",
            detail=gaia_detail,
            last_checked=now,
        ),
    ]

    return SystemStatusResponse(
        backend_status="online",
        database_status=db_status,
        database_dialect=db_dialect,
        ai_mode="gemini" if settings.gemini_enabled else "deterministic_fallback",
        gemini_configured=settings.gemini_enabled,
        gemini_model=settings.gemini_model if settings.gemini_enabled else None,
        integrations=integrations,
        timestamp=now,
    )
