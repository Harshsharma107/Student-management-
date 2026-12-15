"""Application configuration loaded from environment variables."""

from functools import lru_cache
import os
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

    # Database (env var overrides; serverless Vercel requires external PostgreSQL)
    DATABASE_URL: Optional[str] = None
    DB_POOL_SIZE: int = 10
    DB_MAX_OVERFLOW: int = 20

    # Initial admin / seed defaults (passwords must come from environment variables, never hardcoded)
    SEED_DEMO_DATA: bool = True
    ADMIN_USERNAME: Optional[str] = None
    ADMIN_EMAIL: Optional[str] = None
    ADMIN_PASSWORD: Optional[str] = None
    DEFAULT_ADMIN_USERNAME: str = "admin"
    DEFAULT_ADMIN_EMAIL: str = "admin@edupulse.edu"
    DEFAULT_ADMIN_PASSWORD: Optional[str] = None
    DEFAULT_STAFF_USERNAME: str = "registrar"
    DEFAULT_STAFF_EMAIL: str = "registrar@edupulse.edu"
    DEFAULT_STAFF_PASSWORD: Optional[str] = None

    @property
    def effective_admin_username(self) -> str:
        """Return ADMIN_USERNAME if set, otherwise DEFAULT_ADMIN_USERNAME."""
        return (self.ADMIN_USERNAME or self.DEFAULT_ADMIN_USERNAME).strip()

    @property
    def effective_admin_email(self) -> str:
        """Return ADMIN_EMAIL if set, otherwise DEFAULT_ADMIN_EMAIL."""
        return (self.ADMIN_EMAIL or self.DEFAULT_ADMIN_EMAIL).strip()

    @property
    def effective_admin_password(self) -> Optional[str]:
        """Return ADMIN_PASSWORD if set, otherwise DEFAULT_ADMIN_PASSWORD."""
        return self.ADMIN_PASSWORD or self.DEFAULT_ADMIN_PASSWORD

    # CORS
    ALLOWED_ORIGINS: str = "http://localhost:8000,http://127.0.0.1:8000,http://localhost"

    # SRE Chaos / Readiness Simulation Flag
    SIMULATE_DB_FAILURE: bool = False

    # Runtime flags computed during validation
    is_vercel: bool = False
    is_database_configured: bool = True
    secret_key_missing_in_prod: bool = False

    @model_validator(mode="after")
    def validate_runtime_settings(self):
        """Normalize DATABASE_URL, detect serverless runtime, and validate secrets safely."""
        self.is_vercel = bool(os.getenv("VERCEL") or os.getenv("VERCEL_ENV"))

        # Normalize PostgreSQL scheme for SQLAlchemy + psycopg v3
        if self.DATABASE_URL:
            url = self.DATABASE_URL.strip()
            if url.startswith("postgres://"):
                url = "postgresql+psycopg://" + url[len("postgres://") :]
            elif url.startswith("postgresql://"):
                url = "postgresql+psycopg://" + url[len("postgresql://") :]
            self.DATABASE_URL = url
            self.is_database_configured = True
        else:
            if self.is_vercel:
                # Never attempt to write SQLite on Vercel's read-only /var/task filesystem
                self.DATABASE_URL = None
                self.is_database_configured = False
            else:
                self.DATABASE_URL = "sqlite:///./sms_local.db"
                self.is_database_configured = True

        # Security check: never invent a weak production secret or crash /health at import
        if not self.SECRET_KEY:
            if self.APP_ENV.lower() == "production" or self.is_vercel:
                self.secret_key_missing_in_prod = True
            else:
                self.SECRET_KEY = secrets.token_urlsafe(32)
        return self

    @property
    def cors_origins(self) -> List[str]:
        """Parse comma-separated CORS origins and include Vercel deployment host if present."""
        origins = [o.strip() for o in self.ALLOWED_ORIGINS.split(",") if o.strip()]
        vercel_url = os.getenv("VERCEL_URL")
        if vercel_url:
            https_origin = f"https://{vercel_url.strip()}"
            if https_origin not in origins:
                origins.append(https_origin)
        return origins

    @property
    def is_sqlite(self) -> bool:
        """Return True when running against SQLite (local dev/tests)."""
        return bool(self.DATABASE_URL and self.DATABASE_URL.startswith("sqlite"))

    @field_validator("LOG_LEVEL")
    @classmethod
    def normalize_log_level(cls, v: str) -> str:
        return v.upper()


@lru_cache
def get_settings() -> Settings:
    """Cached settings singleton."""
    return Settings()
