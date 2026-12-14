"""SQLAlchemy database engine, session management, and readiness checks."""

import logging
from typing import Generator, Optional
from fastapi import HTTPException, status
from sqlalchemy import create_engine, event, text
from sqlalchemy.engine import Engine
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker
from sqlalchemy.pool import NullPool

from app.core.config import get_settings

logger = logging.getLogger(__name__)
settings = get_settings()


def _build_engine() -> Optional[Engine]:
    """Create the SQLAlchemy engine configured for PostgreSQL, serverless, or SQLite."""
    if not settings.is_database_configured or not settings.DATABASE_URL:
        logger.error(
            "DATABASE_URL is not configured. Database-backed endpoints will return 503."
        )
        return None

    if settings.is_sqlite:
        db_engine = create_engine(
            settings.DATABASE_URL,
            connect_args={"check_same_thread": False},
            future=True,
        )

        # Enforce foreign key constraints in SQLite to match PostgreSQL behavior
        @event.listens_for(db_engine, "connect")
        def _set_sqlite_pragma(dbapi_connection, _connection_record):
            cursor = dbapi_connection.cursor()
            cursor.execute("PRAGMA foreign_keys=ON")
            cursor.close()

        return db_engine

    # In serverless environments (Vercel), use NullPool so each invocation doesn't exhaust DB limits
    if settings.is_vercel:
        return create_engine(
            settings.DATABASE_URL,
            poolclass=NullPool,
            pool_pre_ping=True,
            future=True,
        )

    return create_engine(
        settings.DATABASE_URL,
        pool_pre_ping=True,
        pool_size=settings.DB_POOL_SIZE,
        max_overflow=settings.DB_MAX_OVERFLOW,
        future=True,
    )


engine = _build_engine()
SessionLocal = (
    sessionmaker(autocommit=False, autoflush=False, bind=engine, future=True)
    if engine is not None
    else None
)


class Base(DeclarativeBase):
    """Base class for all SQLAlchemy ORM models."""


def get_db() -> Generator[Session, None, None]:
    """FastAPI dependency that yields a transactional database session."""
    if SessionLocal is None:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Database is not configured. Set the DATABASE_URL environment variable.",
        )
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def check_database_connection() -> bool:
    """Verify the database is reachable (used by GET /ready)."""
    if settings.SIMULATE_DB_FAILURE:
        logger.warning("SIMULATE_DB_FAILURE is enabled; failing readiness check")
        return False
    if engine is None:
        return False
    try:
        with engine.connect() as conn:
            conn.execute(text("SELECT 1"))
        return True
    except Exception as exc:
        logger.error("Database readiness check failed: %s", exc)
        return False
