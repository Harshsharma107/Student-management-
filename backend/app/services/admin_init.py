"""Secure, idempotent initial admin account initialization service."""

import logging
from typing import Optional, Tuple
from sqlalchemy import func
from sqlalchemy.orm import Session

from app.core.config import Settings, get_settings
from app.core.security import hash_password
from app.models.user import User

logger = logging.getLogger(__name__)


def ensure_initial_admin(
    db: Session,
    *,
    username: Optional[str] = None,
    email: Optional[str] = None,
    password: Optional[str] = None,
    app_settings: Optional[Settings] = None,
) -> Tuple[Optional[User], bool]:
    """Create the initial admin user idempotently if no admin account exists.

    Never deletes or overwrites existing users or student records, and never
    hardcodes a default password. Returns (user, created_flag).
    """
    cfg = app_settings or get_settings()
    target_username = (username or cfg.effective_admin_username).strip()
    target_email = (email or cfg.effective_admin_email).strip()
    target_password = password if password is not None else cfg.effective_admin_password

    # Check whether an admin account or matching username/email already exists
    existing_admin = (
        db.query(User)
        .filter(
            (User.role == "admin")
            | (func.lower(User.username) == target_username.lower())
            | (func.lower(User.email) == target_email.lower())
        )
        .first()
    )
    if existing_admin is not None:
        logger.info(
            "Initial admin/user '%s' (role=%s) already exists; skipping creation.",
            existing_admin.username,
            existing_admin.role,
        )
        return existing_admin, False

    if not target_password:
        logger.warning(
            "No admin user exists and neither ADMIN_PASSWORD nor DEFAULT_ADMIN_PASSWORD is set; "
            "skipping automatic admin creation."
        )
        return None, False

    if len(target_password) < 6:
        raise ValueError("Admin password must be at least 6 characters long.")
    if len(target_password.encode("utf-8")) > 72:
        raise ValueError("Admin password exceeds bcrypt's 72-byte maximum length.")

    admin = User(
        username=target_username,
        email=target_email,
        full_name="System Administrator",
        hashed_password=hash_password(target_password),
        role="admin",
        is_active=True,
    )
    db.add(admin)
    db.commit()
    db.refresh(admin)
    logger.info("Created initial admin user '%s'.", admin.username)
    return admin, True
