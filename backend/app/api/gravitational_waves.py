"""GWOSC Gravitational Wave Observatory API routes."""

from typing import Optional

from fastapi import APIRouter, HTTPException, Query, status

from app.schemas.gravitational_waves import (
    GWEventListResponse,
    GWEventRecord,
    GWWaveformResponse,
)
from app.services import gwosc_service

router = APIRouter(prefix="/api/gravitational-waves", tags=["Gravitational Waves"])


@router.get("/events", response_model=GWEventListResponse)
async def list_events(
    search: Optional[str] = Query(default=None, max_length=80),
    classification: Optional[str] = Query(default=None, max_length=32),
    page: int = Query(default=1, ge=1, le=100),
    page_size: int = Query(default=15, ge=1, le=50),
) -> GWEventListResponse:
    return await gwosc_service.list_gw_events(
        search=search,
        classification=classification,
        page=page,
        page_size=page_size,
    )


@router.get("/events/{event_id}", response_model=GWEventRecord)
async def get_event(event_id: str) -> GWEventRecord:
    ev = await gwosc_service.get_gw_event(event_id)
    if ev is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Gravitational-wave event '{event_id}' not found.",
        )
    return ev


@router.get("/events/{event_id}/waveform", response_model=GWWaveformResponse)
async def get_event_waveform(
    event_id: str,
    detector: str = Query(default="H1", max_length=10),
) -> GWWaveformResponse:
    wf = await gwosc_service.get_gw_waveform(event_id, detector=detector)
    if wf is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Waveform model unavailable; event '{event_id}' not found.",
        )
    return wf
