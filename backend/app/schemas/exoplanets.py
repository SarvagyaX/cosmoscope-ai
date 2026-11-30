"""Exoplanet Archive schemas."""

from typing import List, Optional

from pydantic import BaseModel, Field


class ExoplanetRecord(BaseModel):
    pl_name: str
    hostname: str
    discoverymethod: Optional[str] = None
    disc_year: Optional[int] = None
    pl_rade: Optional[float] = Field(default=None, description="Planet radius in Earth radii")
    pl_bmasse: Optional[float] = Field(default=None, description="Planet mass/M*sin(i) in Earth masses")
    pl_orbper: Optional[float] = Field(default=None, description="Orbital period in days")
    pl_orbsmax: Optional[float] = Field(default=None, description="Semi-major axis in AU")
    pl_orbeccen: Optional[float] = Field(default=None, description="Orbital eccentricity")
    pl_eqt: Optional[float] = Field(default=None, description="Equilibrium temperature in K")
    st_teff: Optional[float] = Field(default=None, description="Host star effective temperature in K")
    st_rad: Optional[float] = Field(default=None, description="Host star radius in Solar radii")
    st_mass: Optional[float] = Field(default=None, description="Host star mass in Solar masses")
    sy_dist: Optional[float] = Field(default=None, description="System distance in parsecs")
    ra: Optional[float] = None
    dec: Optional[float] = None
    data_source: str = "NASA Exoplanet Archive TAP"
    source_status: str = "live"


class ExoplanetListResponse(BaseModel):
    items: List[ExoplanetRecord]
    total: int
    page: int
    page_size: int
    source: str
    source_status: str
    retrieved_at: str
    note: Optional[str] = None


class ExoplanetDetailResponse(BaseModel):
    planet: ExoplanetRecord
    system_planets: List[ExoplanetRecord]
    source: str
    source_status: str
    retrieved_at: str
    visualization_note: str


class ExoplanetCompareRequest(BaseModel):
    planet_names: List[str] = Field(min_length=2, max_length=6)


class ExoplanetCompareResponse(BaseModel):
    planets: List[ExoplanetRecord]
    missing: List[str]
    source: str
    source_status: str
    retrieved_at: str
