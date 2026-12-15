"""Authentication and RBAC user management endpoints."""

import logging
from typing import List
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import func
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.database import get_db
from app.core.exceptions import ConflictException, NotFoundException
from app.core.metrics import AUTH_LOGIN_ATTEMPTS_TOTAL
from app.core.security import (
    create_access_token,
    get_current_user,
    hash_password,
    require_roles,
    verify_password,
)
from app.models.user import User
from app.schemas.auth import (
    LoginRequest,
    TokenResponse,
    UserCreate,
    UserOut,
    UserUpdate,
)
from app.schemas.common import MessageResponse
from app.services.admin_init import ensure_initial_admin

logger = logging.getLogger(__name__)
settings = get_settings()
router = APIRouter(prefix="/auth", tags=["Authentication"])


@router.post("/login", response_model=TokenResponse)
def login(payload: LoginRequest, db: Session = Depends(get_db)):
    """Authenticate user credentials and return a signed JWT access token."""
    # Serverless-safe idempotent bootstrap: if DB has zero admins and env password is set, create once
    if (
        settings.effective_admin_password
        and db.query(User.id).filter(User.role == "admin").first() is None
    ):
        ensure_initial_admin(db, app_settings=settings)

    identifier = payload.username.strip().lower()
    user = (
        db.query(User)
        .filter(
            (func.lower(User.username) == identifier)
            | (func.lower(User.email) == identifier)
        )
        .first()
    )
    if user is None:
        if db.query(User.id).filter(User.role == "admin").first() is None:
            logger.warning(
                "Login failed for '%s': no admin user exists in database. "
                "Set ADMIN_USERNAME/ADMIN_PASSWORD and run scripts/init_admin.py.",
                payload.username,
            )
        else:
            logger.warning("Failed login attempt for username='%s'", payload.username)
        AUTH_LOGIN_ATTEMPTS_TOTAL.labels(outcome="failure").inc()
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid username or password.",
        )

    if not verify_password(payload.password, user.hashed_password):
        AUTH_LOGIN_ATTEMPTS_TOTAL.labels(outcome="failure").inc()
        logger.warning("Failed login attempt for username='%s'", payload.username)
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid username or password.",
        )

    if not user.is_active:
        AUTH_LOGIN_ATTEMPTS_TOTAL.labels(outcome="failure").inc()
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="User account is deactivated.",
        )

    token = create_access_token(subject=user.username, role=user.role)
    AUTH_LOGIN_ATTEMPTS_TOTAL.labels(outcome="success").inc()
    logger.info("User '%s' (role=%s) logged in", user.username, user.role)

    return TokenResponse(
        access_token=token,
        expires_in_minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES,
        user=UserOut.model_validate(user),
    )


@router.post("/logout", response_model=MessageResponse)
def logout(current_user: User = Depends(get_current_user)):
    """Stateless JWT logout endpoint (client discards token; logged for audit)."""
    logger.info("User '%s' logged out", current_user.username)
    return MessageResponse(message="Logged out successfully.")


@router.get("/me", response_model=UserOut)
def get_me(current_user: User = Depends(get_current_user)):
    """Return profile of the currently authenticated user."""
    return current_user


@router.get(
    "/users",
    response_model=List[UserOut],
    dependencies=[Depends(require_roles("admin"))],
)
def list_users(db: Session = Depends(get_db)):
    """Admin-only: list all system users."""
    return db.query(User).order_by(User.id.asc()).all()


@router.post(
    "/users",
    response_model=UserOut,
    status_code=status.HTTP_201_CREATED,
    dependencies=[Depends(require_roles("admin"))],
)
def create_user(payload: UserCreate, db: Session = Depends(get_db)):
    """Admin-only: create a new system user with role-based permissions."""
    existing = (
        db.query(User)
        .filter((User.username == payload.username) | (User.email == payload.email))
        .first()
    )
    if existing:
        raise ConflictException("A user with this username or email already exists.")

    user = User(
        username=payload.username,
        email=payload.email,
        full_name=payload.full_name,
        hashed_password=hash_password(payload.password),
        role=payload.role,
        is_active=True,
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    return user


@router.patch(
    "/users/{user_id}",
    response_model=UserOut,
    dependencies=[Depends(require_roles("admin"))],
)
def update_user(
    user_id: int,
    payload: UserUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Admin-only: update user role or activation status."""
    user = db.query(User).filter(User.id == user_id).first()
    if user is None:
        raise NotFoundException("User", user_id)

    if user.id == current_user.id and payload.is_active is False:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="You cannot deactivate your own active admin account.",
        )

    update_data = payload.model_dump(exclude_unset=True)
    for field, value in update_data.items():
        setattr(user, field, value)

    db.commit()
    db.refresh(user)
    return user
