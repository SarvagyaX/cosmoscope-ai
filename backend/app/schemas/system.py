"""System health and integration status schemas."""

from typing import List, Optional

from pydantic import BaseModel


class HealthResponse(BaseModel):
    status: str
    app_name: str
    environment: str
    timestamp: str


class IntegrationStatus(BaseModel):
    name: str
    status: str
    mode: str
    detail: str
    last_checked: str


class SystemStatusResponse(BaseModel):
    backend_status: str
    database_status: str
    database_dialect: str
    ai_mode: str
    gemini_configured: bool
    gemini_model: Optional[str] = None
    integrations: List[IntegrationStatus]
    timestamp: str
