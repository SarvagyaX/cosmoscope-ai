"""Authentication and user preference schemas."""

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, EmailStr, Field


class RegisterRequest(BaseModel):
    email: EmailStr
    full_name: str = Field(min_length=2, max_length=120)
    password: str = Field(min_length=8, max_length=128)


class LoginRequest(BaseModel):
    email: EmailStr
    password: str = Field(min_length=1, max_length=128)


class UserPreferenceResponse(BaseModel):
    default_cosmology_model: str
    preferred_distance_unit: str
    preferred_mass_unit: str
    gaia_query_limit: int
    updated_at: datetime

    model_config = {"from_attributes": True}


class UserPreferenceUpdate(BaseModel):
    default_cosmology_model: Literal["Planck18", "Planck15", "WMAP9"] = "Planck18"
    preferred_distance_unit: Literal["Mpc", "Gpc", "ly", "pc"] = "Mpc"
    preferred_mass_unit: Literal["solar_mass", "kg", "earth_mass", "jupiter_mass"] = "solar_mass"
    gaia_query_limit: int = Field(default=120, ge=20, le=300)


class UserResponse(BaseModel):
    id: str
    email: EmailStr
    full_name: str
    is_active: bool
    created_at: datetime
    preferences: UserPreferenceResponse | None = None

    model_config = {"from_attributes": True}


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: UserResponse
