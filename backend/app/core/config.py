"""Application configuration loaded from environment variables."""

from functools import lru_cache
import secrets
from typing import List, Optional
from pydantic import field_validator, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Centralized typed configuration for the Student Management System."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    # Application metadata
    APP_NAME: str = "EduPulse Student Management System"
    APP_ENV: str = "development"
    APP_VERSION: str = "1.0.0"
    DEBUG: bool = False
    LOG_LEVEL: str = "INFO"
    LOG_FORMAT: str = "json"  # "json" (for Loki/Docker) or "text" (for local console)

    # Security & JWT (SECRET_KEY must be set via env in production)
    SECRET_KEY: Optional[str] = None
    JWT_ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 480

    # Database
    DATABASE_URL: str = "sqlite:///./sms_local.db"
    DB_POOL_SIZE: int = 10
    DB_MAX_OVERFLOW: int = 20

    # Seed defaults (passwords must come from environment variables, never hardcoded)
    SEED_DEMO_DATA: bool = True
    DEFAULT_ADMIN_USERNAME: str = "admin"
    DEFAULT_ADMIN_EMAIL: str = "admin@edupulse.edu"
    DEFAULT_ADMIN_PASSWORD: Optional[str] = None
    DEFAULT_STAFF_USERNAME: str = "registrar"
    DEFAULT_STAFF_EMAIL: str = "registrar@edupulse.edu"
    DEFAULT_STAFF_PASSWORD: Optional[str] = None

    # CORS
    ALLOWED_ORIGINS: str = "http://localhost:8000,http://127.0.0.1:8000,http://localhost"

    # SRE Chaos / Readiness Simulation Flag
    SIMULATE_DB_FAILURE: bool = False

    @model_validator(mode="after")
    def validate_security_settings(self):
        """Require explicit SECRET_KEY in production; generate ephemeral key in dev."""
        if not self.SECRET_KEY:
            if self.APP_ENV.lower() == "production":
                raise ValueError("SECRET_KEY environment variable must be set in production.")
            self.SECRET_KEY = secrets.token_urlsafe(32)
        return self

    @property
    def cors_origins(self) -> List[str]:
        """Parse comma-separated CORS origins into a list."""
        return [o.strip() for o in self.ALLOWED_ORIGINS.split(",") if o.strip()]

    @property
    def is_sqlite(self) -> bool:
        """Return True when running against SQLite (local dev/tests)."""
        return self.DATABASE_URL.startswith("sqlite")

    @field_validator("LOG_LEVEL")
    @classmethod
    def normalize_log_level(cls, v: str) -> str:
        return v.upper()


@lru_cache
def get_settings() -> Settings:
    """Cached settings singleton."""
    return Settings()
