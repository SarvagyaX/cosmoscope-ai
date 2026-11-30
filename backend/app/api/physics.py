"""Deterministic astrophysics calculator API routes."""

from fastapi import APIRouter, HTTPException, status

from app.schemas.physics import (
    BlackHoleRequest,
    BlackHoleResponse,
    CosmologyRequest,
    CosmologyResponse,
    ExoplanetTempRequest,
    ExoplanetTempResponse,
    GravitationalWaveCalcRequest,
    GravitationalWaveCalcResponse,
    OrbitRequest,
    OrbitResponse,
    StellarRequest,
    StellarResponse,
)
from app.services import physics_service

router = APIRouter(prefix="/api/physics", tags=["Cosmic Physics Laboratory"])


@router.post("/black-hole", response_model=BlackHoleResponse)
def calc_black_hole(payload: BlackHoleRequest) -> BlackHoleResponse:
    try:
        return physics_service.calculate_black_hole_properties(payload)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=str(exc)) from exc


@router.post("/cosmology", response_model=CosmologyResponse)
def calc_cosmology(payload: CosmologyRequest) -> CosmologyResponse:
    try:
        return physics_service.calculate_cosmological_distance(payload)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=str(exc)) from exc


@router.post("/orbit", response_model=OrbitResponse)
def calc_orbit(payload: OrbitRequest) -> OrbitResponse:
    try:
        return physics_service.calculate_orbital_properties(payload)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=str(exc)) from exc


@router.post("/stellar", response_model=StellarResponse)
def calc_stellar(payload: StellarRequest) -> StellarResponse:
    try:
        return physics_service.calculate_stellar_properties(payload)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=str(exc)) from exc


@router.post("/exoplanet-temperature", response_model=ExoplanetTempResponse)
def calc_exoplanet_temp(payload: ExoplanetTempRequest) -> ExoplanetTempResponse:
    try:
        return physics_service.calculate_exoplanet_temperature(payload)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=str(exc)) from exc


@router.post("/gravitational-wave", response_model=GravitationalWaveCalcResponse)
def calc_gravitational_wave(payload: GravitationalWaveCalcRequest) -> GravitationalWaveCalcResponse:
    try:
        return physics_service.calculate_gravitational_wave_inspiral(payload)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=str(exc)) from exc
