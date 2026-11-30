"""ESA Gaia star catalog API routes."""

from typing import Optional

from fastapi import APIRouter, HTTPException, Query, status

from app.schemas.stars import GaiaStarListResponse, GaiaStarRecord
from app.services import gaia_service

router = APIRouter(prefix="/api/stars", tags=["Gaia Stars"])


@router.get("", response_model=GaiaStarListResponse)
async def list_stars(
    search: Optional[str] = Query(default=None, max_length=80),
    max_mag: Optional[float] = Query(default=10.0, ge=-5.0, le=22.0),
    min_parallax: Optional[float] = Query(default=5.0, ge=0.1),
    limit: int = Query(default=80, ge=10, le=250),
) -> GaiaStarListResponse:
    return await gaia_service.search_gaia_stars(
        search=search,
        max_mag=max_mag,
        min_parallax=min_parallax,
        limit=limit,
    )


@router.get("/{source_id}", response_model=GaiaStarRecord)
async def get_star(source_id: str) -> GaiaStarRecord:
    star = await gaia_service.get_gaia_star(source_id)
    if star is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Gaia source '{source_id}' not found.",
        )
    return star
