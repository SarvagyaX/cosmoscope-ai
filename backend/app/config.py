"""Application configuration loaded from environment variables."""

from functools import lru_cache
from typing import List

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Typed application settings."""

    model_config = SettingsConfigDict(
        env_file=(".env", "../.env"),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    app_name: str = "COSMOSCOPE AI"
    environment: str = "development"
    log_level: str = "INFO"

    backend_host: str = "0.0.0.0"
    backend_port: int = 8000
    cors_origins: str = "http://localhost:5173,http://127.0.0.1:5173"
    max_request_size_bytes: int = 1_048_576  # 1 MB

    jwt_secret_key: str = "dev-only-insecure-secret-override-via-env"
    jwt_algorithm: str = "HS256"
    jwt_access_token_expire_minutes: int = 1440

    database_url: str = "sqlite:///./cosmoscope_local.db"

    gemini_api_key: str = ""
    gemini_model: str = "gemini-2.5-flash"

    research_rate_limit_per_minute: int = 20

    external_api_timeout_seconds: float = 12.0
    cache_ttl_seconds: int = 900
    nasa_tap_url: str = "https://exoplanetarchive.ipac.caltech.edu/TAP/sync"
    gwosc_api_url: str = "https://gwosc.org/eventapi/json"
    gaia_tap_url: str = "https://gea.esac.esa.int/tap-server/tap/sync"
    gaia_mirror_tap_url: str = "https://gaia.ari.uni-heidelberg.de/tap/sync"

    @property
    def normalized_database_url(self) -> str:
        url = self.database_url.strip()
        if url.startswith("postgres://"):
            return "postgresql+psycopg2://" + url[len("postgres://") :]
        if url.startswith("postgresql://"):
            return "postgresql+psycopg2://" + url[len("postgresql://") :]
        return url

    @property
    def cors_origins_list(self) -> List[str]:
        return [o.strip().rstrip("/") for o in self.cors_origins.split(",") if o.strip()]

    @property
    def gemini_enabled(self) -> bool:
        return bool(self.gemini_api_key and self.gemini_api_key.strip())


@lru_cache
def get_settings() -> Settings:
    return Settings()
