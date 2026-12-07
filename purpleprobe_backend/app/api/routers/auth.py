"""Signup creates an Organization + its first (owner) User atomically. Login/refresh issue JWTs that
carry both user id and org id (see core/security.py), so every other router can trust the token alone.
"""
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

import jwt

from app.api.deps import get_current_org, get_current_user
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


def _operator_out(user: User) -> OperatorOut:
    return OperatorOut(
        id=user.id, name=user.name, email=user.email, role=user.role,
        avatar_seed=user.avatar_seed, created_at=user.created_at,
    )


def _org_out(org: Organization) -> OrgOut:
    return OrgOut(id=org.id, name=org.name, slug=org.slug, status=org.status)


@router.post("/signup", response_model=AuthResponse, status_code=status.HTTP_201_CREATED)
async def signup(payload: SignupRequest, db: AsyncSession = Depends(get_db)) -> AuthResponse:
    existing = (await db.execute(select(User).where(User.email == payload.email))).scalar_one_or_none()
    if existing is not None:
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
async def login(payload: LoginRequest, db: AsyncSession = Depends(get_db)) -> AuthResponse:
    user = (await db.execute(select(User).where(User.email == payload.email))).scalar_one_or_none()
    if user is None or not verify_password(payload.password, user.hashed_password):
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Incorrect email or password")
    if not user.is_active:
        raise HTTPException(status.HTTP_403_FORBIDDEN, "This account has been disabled")

    org = await db.get(Organization, user.org_id)
    user.last_login_at = utcnow()
    await db.commit()

    return AuthResponse(
        access_token=create_token(user_id=user.id, org_id=user.org_id, token_type="access"),
        refresh_token=create_token(user_id=user.id, org_id=user.org_id, token_type="refresh"),
        user=_operator_out(user), organization=_org_out(org),
    )


@router.post("/refresh", response_model=AuthResponse)
async def refresh(payload: RefreshRequest, db: AsyncSession = Depends(get_db)) -> AuthResponse:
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
