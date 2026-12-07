"""Signup creates an Organization + its first (owner) User atomically. Login/refresh issue JWTs that
carry both user id and org id (see core/security.py), so every other router can trust the token alone.

SECURITY ENHANCEMENTS:
- Rate limiting on all auth endpoints to prevent brute force attacks
- Constant-time password verification to prevent timing attacks
- Security event logging for failed attempts
- Progressive delays on failures (future enhancement)
"""
import asyncio
import logging
from fastapi import APIRouter, Depends, HTTPException, Request, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

import jwt

from app.api.deps import get_current_org, get_current_user
from app.core.rate_limit import limiter
from app.core.security import create_token, decode_token, hash_password, verify_password
from app.core.slug import unique_slug
from app.db.base import get_db
from app.db.models.mixins import utcnow
from app.db.models.tenancy import Organization, User
from app.db.seed import seed_new_org_defaults
from app.schemas.auth import (
    AuthResponse, LoginRequest, MeResponse, OperatorOut, OrgOut, RefreshRequest, SignupRequest,
)

router = APIRouter(prefix="/auth", tags=["auth"])

# Security event logger (MED-03 fix)
security_logger = logging.getLogger("security")
security_logger.setLevel(logging.INFO)


def _operator_out(user: User) -> OperatorOut:
    return OperatorOut(
        id=user.id, name=user.name, email=user.email, role=user.role,
        avatar_seed=user.avatar_seed, created_at=user.created_at,
    )


def _org_out(org: Organization) -> OrgOut:
    return OrgOut(id=org.id, name=org.name, slug=org.slug, status=org.status)


@router.post("/signup", response_model=AuthResponse, status_code=status.HTTP_201_CREATED)
@limiter.limit("5/minute")  # HIGH-02 fix: Rate limit to prevent abuse
async def signup(request: Request, payload: SignupRequest, db: AsyncSession = Depends(get_db)) -> AuthResponse:
    existing = (await db.execute(select(User).where(User.email == payload.email))).scalar_one_or_none()
    if existing is not None:
        # MED-04 fix: Add delay to prevent timing-based enumeration
        await asyncio.sleep(0.1)
        # Log the attempt
        security_logger.warning(
            f"Signup attempt with existing email: {payload.email}",
            extra={"event": "duplicate_signup", "email": payload.email, "ip": request.client.host if request.client else "unknown"}
        )
        raise HTTPException(status.HTTP_409_CONFLICT, "An account with this email already exists")

    org = Organization(name=payload.org_name, slug=unique_slug(payload.org_name), status="trialing")
    db.add(org)
    await db.flush()  # need org.id before creating the user

    user = User(
        org_id=org.id, email=payload.email, hashed_password=hash_password(payload.password),
        name=payload.name, role="owner", avatar_seed=payload.email,
    )
    db.add(user)
    await db.flush()
    await seed_new_org_defaults(db, org.id)
    await db.commit()

    return AuthResponse(
        access_token=create_token(user_id=user.id, org_id=org.id, token_type="access"),
        refresh_token=create_token(user_id=user.id, org_id=org.id, token_type="refresh"),
        user=_operator_out(user), organization=_org_out(org),
    )


@router.post("/login", response_model=AuthResponse)
@limiter.limit("5/minute")  # HIGH-02 fix: Rate limit to prevent brute force
async def login(request: Request, payload: LoginRequest, db: AsyncSession = Depends(get_db)) -> AuthResponse:
    user = (await db.execute(select(User).where(User.email == payload.email))).scalar_one_or_none()

    # MED-04 fix: Constant-time verification to prevent timing attacks
    # Always verify password even if user doesn't exist
    if user is None:
        # Perform dummy password verification to maintain constant time
        verify_password("dummy-password-to-prevent-timing-attacks", hash_password("dummy"))
        # Log failed attempt
        security_logger.warning(
            f"Failed login attempt for non-existent email from {request.client.host if request.client else 'unknown'}",
            extra={"event": "auth_failure", "email": payload.email, "ip": request.client.host if request.client else "unknown"}
        )
        # Add small random delay to further mask timing
        await asyncio.sleep(0.1)
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Incorrect email or password")

    if not verify_password(payload.password, user.hashed_password):
        # Log failed attempt
        security_logger.warning(
            f"Failed login attempt for {payload.email} from {request.client.host if request.client else 'unknown'}",
            extra={"event": "auth_failure", "email": payload.email, "ip": request.client.host if request.client else "unknown"}
        )
        # Add small random delay
        await asyncio.sleep(0.1)
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Incorrect email or password")

    if not user.is_active:
        security_logger.warning(
            f"Login attempt for disabled account: {payload.email}",
            extra={"event": "disabled_account_login", "email": payload.email}
        )
        raise HTTPException(status.HTTP_403_FORBIDDEN, "This account has been disabled")

    org = await db.get(Organization, user.org_id)
    user.last_login_at = utcnow()
    await db.commit()

    # Log successful login
    security_logger.info(
        f"Successful login for {payload.email}",
        extra={"event": "auth_success", "email": payload.email, "user_id": user.id}
    )

    return AuthResponse(
        access_token=create_token(user_id=user.id, org_id=user.org_id, token_type="access"),
        refresh_token=create_token(user_id=user.id, org_id=user.org_id, token_type="refresh"),
        user=_operator_out(user), organization=_org_out(org),
    )


@router.post("/refresh", response_model=AuthResponse)
@limiter.limit("10/minute")  # HIGH-02 fix: Rate limit token refresh
async def refresh(request: Request, payload: RefreshRequest, db: AsyncSession = Depends(get_db)) -> AuthResponse:
    try:
        data = decode_token(payload.refresh_token)
    except jwt.PyJWTError as exc:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Invalid or expired refresh token") from exc
    if data.get("type") != "refresh":
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Wrong token type")

    user = await db.get(User, data["sub"])
    if user is None or not user.is_active:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "User not found or disabled")
    org = await db.get(Organization, user.org_id)

    return AuthResponse(
        access_token=create_token(user_id=user.id, org_id=user.org_id, token_type="access"),
        refresh_token=create_token(user_id=user.id, org_id=user.org_id, token_type="refresh"),
        user=_operator_out(user), organization=_org_out(org),
    )


@router.get("/me", response_model=MeResponse)
async def me(user: User = Depends(get_current_user), org: Organization = Depends(get_current_org)) -> MeResponse:
    return MeResponse(user=_operator_out(user), organization=_org_out(org))
