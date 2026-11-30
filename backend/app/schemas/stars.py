"""ESA Gaia star catalog schemas."""

from typing import List, Optional

from pydantic import BaseModel, Field


class GaiaStarRecord(BaseModel):
    source_id: str
    designation: str
    ra: float = Field(description="Right Ascension in degrees (ICRS)")
    dec: float = Field(description="Declination in degrees (ICRS)")
    parallax: Optional[float] = Field(default=None, description="Parallax in mas")
    parallax_error: Optional[float] = None
    pmra: Optional[float] = Field(default=None, description="Proper motion RA in mas/yr")
    pmdec: Optional[float] = Field(default=None, description="Proper motion Dec in mas/yr")
    phot_g_mean_mag: Optional[float] = Field(default=None, description="Gaia G-band magnitude")
    bp_rp: Optional[float] = Field(default=None, description="BP-RP color index in mag")
    teff_gspphot: Optional[float] = Field(default=None, description="Estimated effective temperature in K")
    distance_pc: Optional[float] = Field(
        default=None,
        description="Estimated distance in parsecs (1000/parallax when parallax > 0 and SNR >= 5)",
    )
    distance_valid: bool = False
    distance_note: str = ""
    cartesian_x_pc: Optional[float] = None
    cartesian_y_pc: Optional[float] = None
    cartesian_z_pc: Optional[float] = None


class GaiaStarListResponse(BaseModel):
    items: List[GaiaStarRecord]
    total: int
    source: str
    source_status: str
    retrieved_at: str
    coordinate_assumptions: str
    note: Optional[str] = None
