"""FastAPI application entrypoint with observability, SRE probes, and static UI."""

from pathlib import Path
import sys

# Ensure backend/ is on sys.path when invoked from repo root (e.g. Vercel backend.app.main:app)
BACKEND_DIR = Path(__file__).resolve().parent.parent
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from contextlib import asynccontextmanager  # noqa: E402
from datetime import datetime, timezone  # noqa: E402
import logging  # noqa: E402
import time  # noqa: E402
import uuid  # noqa: E402

from fastapi import FastAPI, Request, Response, status  # noqa: E402
from fastapi.middleware.cors import CORSMiddleware  # noqa: E402
from fastapi.responses import FileResponse, JSONResponse  # noqa: E402
from fastapi.staticfiles import StaticFiles  # noqa: E402
from prometheus_client import CONTENT_TYPE_LATEST, generate_latest  # noqa: E402
from sqlalchemy import func  # noqa: E402

from app.core.config import get_settings  # noqa: E402
from app.core.database import Base, SessionLocal, check_database_connection, engine  # noqa: E402
from app.core.exceptions import register_exception_handlers  # noqa: E402
from app.core.logging import request_id_ctx, setup_logging  # noqa: E402
from app.core.metrics import (  # noqa: E402
    APP_INFO,
    DB_UP,
    DOMAIN_ATTENDANCE_RECORDS_TOTAL,
    DOMAIN_COURSES_TOTAL,
    DOMAIN_STUDENTS_TOTAL,
    DOMAIN_TEACHERS_TOTAL,
    HTTP_INFLIGHT_REQUESTS,
    HTTP_REQUEST_DURATION_SECONDS,
    HTTP_REQUESTS_TOTAL,
)
from app.models import Attendance, Course, Student, Teacher  # noqa: E402
from app.routers import attendance, auth, courses, dashboard, marks, students, teachers  # noqa: E402
from app.services.seed import seed_initial_data  # noqa: E402

settings = get_settings()
setup_logging(level=settings.LOG_LEVEL, log_format=settings.LOG_FORMAT)
logger = logging.getLogger(__name__)

APP_START_TIME = datetime.now(timezone.utc)
_REPO_FRONTEND = Path(__file__).resolve().parents[2] / "frontend"
_LOCAL_FRONTEND = Path(__file__).resolve().parent / "frontend"
STATIC_DIR = _REPO_FRONTEND if _REPO_FRONTEND.exists() else _LOCAL_FRONTEND


def _refresh_domain_metrics() -> None:
    """Update business gauge metrics for Prometheus scraping."""
    if SessionLocal is None:
        return
    try:
        with SessionLocal() as db:
            DOMAIN_STUDENTS_TOTAL.set(db.query(func.count(Student.id)).scalar() or 0)
            DOMAIN_COURSES_TOTAL.set(db.query(func.count(Course.id)).scalar() or 0)
            DOMAIN_TEACHERS_TOTAL.set(db.query(func.count(Teacher.id)).scalar() or 0)
            DOMAIN_ATTENDANCE_RECORDS_TOTAL.set(
                db.query(func.count(Attendance.id)).scalar() or 0
            )
    except Exception as exc:
        logger.debug("Skipping domain metrics refresh: %s", exc)


@asynccontextmanager
async def lifespan(_app: FastAPI):
    """Initialize schema (when reachable), seed demo data, and publish app metadata."""
    logger.info("Starting %s v%s (%s)", settings.APP_NAME, settings.APP_VERSION, settings.APP_ENV)
    APP_INFO.info({"version": settings.APP_VERSION, "env": settings.APP_ENV})

    if settings.secret_key_missing_in_prod:
        logger.critical(
            "SECRET_KEY environment variable is not set in production/Vercel! "
            "Authentication endpoints will return 503 until configured."
        )

    if engine is not None and SessionLocal is not None:
        try:
            Base.metadata.create_all(bind=engine)
            with SessionLocal() as db:
                seed_initial_data(db)
            _refresh_domain_metrics()
        except Exception as exc:
            logger.error(
                "Database initialization failed during startup (app remains alive for /health): %s",
                exc,
            )
    else:
        logger.warning("Skipping DB initialization because DATABASE_URL is not configured.")

    yield
    logger.info("Shutting down %s", settings.APP_NAME)


app = FastAPI(
    title=settings.APP_NAME,
    version=settings.APP_VERSION,
    description=(
        "Production-grade Student Management System & Site Reliability Engineering "
        "(SRE) Practice Lab built with FastAPI, PostgreSQL, Prometheus, Grafana & Loki."
    ),
    docs_url="/docs",
    redoc_url="/redoc",
    lifespan=lifespan,
)

# Register centralized error handlers
register_exception_handlers(app)

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.middleware("http")
async def observability_middleware(request: Request, call_next):
    """Attach correlation ID, log structured request telemetry, and record Golden Signals."""
    req_id = request.headers.get("X-Request-ID") or str(uuid.uuid4())[:12]
    token = request_id_ctx.set(req_id)

    # Normalize route template to prevent cardinality explosion in Prometheus labels
    path = request.url.path
    if path.startswith("/static"):
        endpoint_label = "/static/*"
    else:
        endpoint_label = path

    start = time.perf_counter()
    HTTP_INFLIGHT_REQUESTS.inc()
    status_code = 500
    try:
        response = await call_next(request)
        status_code = response.status_code
        # Prefer matched FastAPI route template when available
        route = request.scope.get("route")
        if route is not None and hasattr(route, "path"):
            endpoint_label = route.path
        response.headers["X-Request-ID"] = req_id
        return response
    finally:
        duration = time.perf_counter() - start
        HTTP_INFLIGHT_REQUESTS.dec()
        if endpoint_label != "/metrics":
            HTTP_REQUESTS_TOTAL.labels(
                method=request.method,
                endpoint=endpoint_label,
                status_code=str(status_code),
            ).inc()
            HTTP_REQUEST_DURATION_SECONDS.labels(
                method=request.method,
                endpoint=endpoint_label,
            ).observe(duration)

        if not endpoint_label.startswith("/static") and endpoint_label != "/metrics":
            logger.info(
                "%s %s -> %s (%.2f ms)",
                request.method,
                path,
                status_code,
                duration * 1000,
                extra={
                    "method": request.method,
                    "path": path,
                    "status_code": status_code,
                    "duration_ms": round(duration * 1000, 2),
                    "client_ip": request.client.host if request.client else "-",
                },
            )
        request_id_ctx.reset(token)


# ------------------------------------------------------------------------------
# SRE Health, Readiness & Prometheus Metrics Endpoints
# ------------------------------------------------------------------------------


@app.get("/health", tags=["SRE / Observability"])
def health_check():
    """Liveness probe: verifies the FastAPI process is alive and responsive."""
    uptime_seconds = int((datetime.now(timezone.utc) - APP_START_TIME).total_seconds())
    return {
        "status": "healthy",
        "service": settings.APP_NAME,
        "version": settings.APP_VERSION,
        "environment": settings.APP_ENV,
        "uptime_seconds": uptime_seconds,
        "timestamp": datetime.now(timezone.utc).isoformat(),
    }


@app.get("/ready", tags=["SRE / Observability"])
def readiness_check():
    """Readiness probe: verifies database connectivity and required security settings."""
    db_ok = check_database_connection()
    DB_UP.set(1 if db_ok else 0)
    sec_ok = not settings.secret_key_missing_in_prod

    db_status = (
        "not_configured"
        if not settings.is_database_configured
        else ("connected" if db_ok else "unreachable")
    )
    sec_status = "ok" if sec_ok else "secret_key_not_configured"
    is_ready = db_ok and sec_ok

    payload = {
        "status": "ready" if is_ready else "not_ready",
        "checks": {
            "database": db_status,
            "security": sec_status,
        },
        "timestamp": datetime.now(timezone.utc).isoformat(),
    }

    if not is_ready:
        return JSONResponse(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            content=payload,
        )
    return payload


@app.get("/metrics", tags=["SRE / Observability"], include_in_schema=False)
def metrics():
    """Expose Prometheus metrics endpoint."""
    db_ok = check_database_connection()
    DB_UP.set(1 if db_ok else 0)
    if db_ok:
        _refresh_domain_metrics()
    return Response(content=generate_latest(), media_type=CONTENT_TYPE_LATEST)


# ------------------------------------------------------------------------------
# API v1 Routers
# ------------------------------------------------------------------------------

API_PREFIX = "/api/v1"
app.include_router(auth.router, prefix=API_PREFIX)
app.include_router(dashboard.router, prefix=API_PREFIX)
app.include_router(students.router, prefix=API_PREFIX)
app.include_router(courses.router, prefix=API_PREFIX)
app.include_router(teachers.router, prefix=API_PREFIX)
app.include_router(attendance.router, prefix=API_PREFIX)
app.include_router(marks.router, prefix=API_PREFIX)


# ------------------------------------------------------------------------------
# Frontend Static Files & SPA Entrypoint
# ------------------------------------------------------------------------------

if STATIC_DIR.exists():
    app.mount("/static", StaticFiles(directory=str(STATIC_DIR)), name="static")


@app.get("/", include_in_schema=False)
def serve_frontend():
    """Serve the Student Management SaaS Dashboard."""
    index_file = STATIC_DIR / "index.html"
    if index_file.exists():
        return FileResponse(str(index_file))
    return {"message": "EduPulse Student Management API is running. Visit /docs for Swagger UI."}
