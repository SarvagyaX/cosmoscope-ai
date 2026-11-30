"""Deterministic physics calculator schemas."""

from typing import List, Literal, Optional

from pydantic import BaseModel, Field


class BlackHoleRequest(BaseModel):
    mass: float = Field(gt=0, description="Black hole mass (must be strictly positive)")
    mass_unit: Literal["solar_mass", "kg", "earth_mass", "jupiter_mass"] = "solar_mass"


class BlackHoleResponse(BaseModel):
    calculator: str = "Schwarzschild Radius Calculator"
    input_mass: float
    input_unit: str
    mass_kg: float
    mass_solar: float
    schwarzschild_radius_m: float
    schwarzschild_radius_km: float
    photon_sphere_km: float
    isco_radius_km: float
    hawking_temperature_k: float
    surface_gravity_m_s2: float
    formula: str
    substituted_values: str
    explanation: str
    assumptions: List[str]
    units: dict[str, str]


class CosmologyRequest(BaseModel):
    redshift: float = Field(ge=0.0, le=50.0, description="Cosmological redshift z in [0, 50]")
    model: Literal["Planck18", "Planck15", "WMAP9", "CustomFlatLCDM"] = "Planck18"
    h0: Optional[float] = Field(default=67.4, gt=20.0, lt=120.0)
    omega_m0: Optional[float] = Field(default=0.315, gt=0.01, lt=1.0)


class CosmologyResponse(BaseModel):
    calculator: str = "Cosmological Distance Calculator"
    redshift: float
    model_name: str
    h0_km_s_mpc: float
    omega_m0: float
    omega_lambda0: float
    comoving_distance_mpc: float
    luminosity_distance_mpc: float
    angular_diameter_distance_mpc: float
    lookback_time_gyr: float
    age_at_z_gyr: float
    hubble_at_z_km_s_mpc: float
    formula: str
    explanation: str
    assumptions: List[str]
    units: dict[str, str]


class OrbitRequest(BaseModel):
    central_mass: float = Field(gt=0)
    mass_unit: Literal["solar_mass", "earth_mass", "kg", "jupiter_mass"] = "solar_mass"
    orbital_radius: float = Field(gt=0)
    radius_unit: Literal["au", "km", "m", "earth_radius"] = "au"


class OrbitResponse(BaseModel):
    calculator: str = "Keplerian Orbital Period Calculator"
    central_mass_kg: float
    semi_major_axis_m: float
    semi_major_axis_au: float
    orbital_period_seconds: float
    orbital_period_days: float
    orbital_period_years: float
    orbital_velocity_m_s: float
    orbital_velocity_km_s: float
    escape_velocity_km_s: float
    formula: str
    substituted_values: str
    explanation: str
    assumptions: List[str]
    units: dict[str, str]


class StellarRequest(BaseModel):
    solve_for: Literal["luminosity", "radius", "temperature"] = "luminosity"
    radius_solar: Optional[float] = Field(default=1.0, gt=0, le=5000)
    temperature_k: Optional[float] = Field(default=5772.0, gt=100, le=500000)
    luminosity_solar: Optional[float] = Field(default=1.0, gt=0, le=1e9)


class StellarResponse(BaseModel):
    calculator: str = "Stellar Properties Calculator"
    solved_for: str
    luminosity_watts: float
    luminosity_solar: float
    radius_m: float
    radius_solar: float
    temperature_k: float
    peak_wavelength_nm: float
    spectral_class_estimate: str
    formula: str
    substituted_values: str
    explanation: str
    assumptions: List[str]
    units: dict[str, str]


class ExoplanetTempRequest(BaseModel):
    stellar_luminosity_solar: float = Field(gt=0, le=1e7)
    orbital_distance_au: float = Field(gt=0, le=10000)
    bond_albedo: float = Field(ge=0.0, lt=1.0, default=0.3)
    redistribution: Literal["full", "dayside"] = "full"


class ExoplanetTempResponse(BaseModel):
    calculator: str = "Exoplanet Equilibrium Temperature Calculator"
    equilibrium_temperature_k: float
    equilibrium_temperature_c: float
    insolation_earth_flux: float
    bond_albedo: float
    redistribution_mode: str
    redistribution_factor: float
    formula: str
    substituted_values: str
    explanation: str
    assumptions: List[str]
    units: dict[str, str]


class GravitationalWaveCalcRequest(BaseModel):
    mass_1_solar: float = Field(gt=0.1, le=1000.0)
    mass_2_solar: float = Field(gt=0.1, le=1000.0)
    luminosity_distance_mpc: float = Field(gt=0.01, le=20000.0)
    gw_frequency_hz: float = Field(gt=1.0, le=5000.0, default=100.0)


class GravitationalWaveCalcResponse(BaseModel):
    calculator: str = "Gravitational-Wave Binary Inspiral Educational Analysis"
    mass_1_solar: float
    mass_2_solar: float
    total_mass_solar: float
    reduced_mass_solar: float
    chirp_mass_solar: float
    symmetric_mass_ratio: float
    isco_gw_frequency_hz: float
    characteristic_strain_h0: float
    time_to_merger_s: float
    frequency_derivative_hz_s: float
    gw_luminosity_watts: float
    formula: str
    substituted_values: str
    explanation: str
    assumptions: List[str]
    limitations: List[str]
    units: dict[str, str]
