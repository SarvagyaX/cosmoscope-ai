"""Gravitational Wave Observatory schemas."""

from typing import List, Optional

from pydantic import BaseModel, Field


class GWEventRecord(BaseModel):
    event_id: str
    common_name: str
    catalog: str
    gps_time: Optional[float] = None
    utc_time: Optional[str] = None
    classification: Optional[str] = Field(default=None, description="BBH, BNS, NSBH, or Unknown")
    mass_1_source: Optional[float] = Field(default=None, description="Primary mass in Solar masses")
    mass_1_lower: Optional[float] = None
    mass_1_upper: Optional[float] = None
    mass_2_source: Optional[float] = Field(default=None, description="Secondary mass in Solar masses")
    mass_2_lower: Optional[float] = None
    mass_2_upper: Optional[float] = None
    total_mass_source: Optional[float] = None
    chirp_mass_source: Optional[float] = None
    final_mass_source: Optional[float] = None
    luminosity_distance: Optional[float] = Field(default=None, description="Distance in Mpc")
    luminosity_distance_lower: Optional[float] = None
    luminosity_distance_upper: Optional[float] = None
    redshift: Optional[float] = None
    network_matched_filter_snr: Optional[float] = None
    far: Optional[float] = Field(default=None, description="False alarm rate (yr^-1)")
    detectors: List[str] = Field(default_factory=list)
    reference_url: Optional[str] = None
    source_status: str = "live"


class GWEventListResponse(BaseModel):
    items: List[GWEventRecord]
    total: int
    page: int
    page_size: int
    source: str
    source_status: str
    retrieved_at: str
    note: Optional[str] = None


class GWStrainPoint(BaseModel):
    time_s: float
    strain: float


class GWFrequencyPoint(BaseModel):
    frequency_hz: float
    amplitude: float


class GWWaveformResponse(BaseModel):
    event_id: str
    common_name: str
    detector: str
    sample_rate_hz: float
    data_mode: str = Field(
        default="observed",
        description="observed | cached | synthetic_educational",
    )
    is_synthetic_educational: bool
    provenance: str
    processing_applied: str = ""
    source_url: Optional[str] = None
    gps_start: Optional[float] = None
    gps_end: Optional[float] = None
    explanation: str
    strain_units: str = "dimensionless strain (ΔL/L)"
    time_series: List[GWStrainPoint]
    frequency_spectrum: List[GWFrequencyPoint]
    retrieved_at: str
