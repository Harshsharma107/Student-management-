"""Secure, idempotent CLI to initialize the initial admin account from environment variables.

Usage:
    # Set DATABASE_URL, ADMIN_USERNAME, ADMIN_EMAIL (optional), and ADMIN_PASSWORD in environment
    python scripts/init_admin.py
"""

from pathlib import Path
import sys

REPO_ROOT = Path(__file__).resolve().parent.parent
BACKEND_DIR = REPO_ROOT / "backend"
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from sqlalchemy import inspect  # noqa: E402

from app.core.config import get_settings  # noqa: E402
from app.core.database import SessionLocal, engine  # noqa: E402
from app.services.admin_init import ensure_initial_admin  # noqa: E402


def main() -> int:
    """Connect to configured database and ensure the initial admin account exists."""
    settings = get_settings()
    if engine is None or SessionLocal is None:
        print(
            "ERROR: DATABASE_URL is not configured. Set DATABASE_URL before running init_admin.py.",
            file=sys.stderr,
        )
        return 1

    inspector = inspect(engine)
    if not inspector.has_table("users"):
        print(
            "ERROR: 'users' table does not exist yet. Run Alembic migrations first:\n"
            "  alembic -c backend/alembic.ini upgrade head",
            file=sys.stderr,
        )
        return 1

    if not settings.effective_admin_password:
        print(
            "ERROR: Neither ADMIN_PASSWORD nor DEFAULT_ADMIN_PASSWORD is set in the environment.",
            file=sys.stderr,
        )
        return 1

    with SessionLocal() as db:
        admin, created = ensure_initial_admin(db, app_settings=settings)
        if admin is None:
            print("ERROR: Admin initialization skipped.", file=sys.stderr)
            return 1
        if created:
            print(f"SUCCESS: Created initial admin account '{admin.username}' (role={admin.role}).")
        else:
            print(
                f"OK: Admin account '{admin.username}' (role={admin.role}) already exists. "
                "No changes made."
            )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
