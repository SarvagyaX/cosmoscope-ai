"""NASA Exoplanet Archive API routes."""

from typing import Optional

from fastapi import APIRouter, HTTPException, Query, status

from app.schemas.exoplanets import (
    ExoplanetCompareRequest,
    ExoplanetCompareResponse,
    ExoplanetDetailResponse,
    ExoplanetListResponse,
)
from app.services import nasa_service

router = APIRouter(prefix="/api/exoplanets", tags=["Exoplanets"])


@router.get("", response_model=ExoplanetListResponse)
async def list_exoplanets(
    search: Optional[str] = Query(default=None, max_length=100),
    method: Optional[str] = Query(default=None, max_length=60),
    year: Optional[int] = Query(default=None, ge=1990, le=2100),
    min_radius: Optional[float] = Query(default=None, ge=0),
    max_radius: Optional[float] = Query(default=None, ge=0),
    max_period: Optional[float] = Query(default=None, gt=0),
    sort_by: str = Query(default="pl_name"),
    sort_dir: str = Query(default="asc", pattern="^(asc|desc)$"),
    page: int = Query(default=1, ge=1, le=100),
    page_size: int = Query(default=18, ge=1, le=50),
) -> ExoplanetListResponse:
    return await nasa_service.search_exoplanets(
        search=search,
        method=method,
        year=year,
        min_radius=min_radius,
        max_radius=max_radius,
        max_period=max_period,
        sort_by=sort_by,
        sort_dir=sort_dir,
        page=page,
        page_size=page_size,
    )


@router.post("/compare", response_model=ExoplanetCompareResponse)
async def compare_exoplanets(payload: ExoplanetCompareRequest) -> ExoplanetCompareResponse:
    return await nasa_service.compare_exoplanets(payload.planet_names)


@router.get("/{planet_name}", response_model=ExoplanetDetailResponse)
async def get_exoplanet(planet_name: str) -> ExoplanetDetailResponse:
    detail = await nasa_service.get_exoplanet_details(planet_name)
    if detail is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Exoplanet '{planet_name}' was not found in the archive.",
        )
    return detail
