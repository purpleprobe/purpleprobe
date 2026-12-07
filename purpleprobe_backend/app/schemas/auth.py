from datetime import datetime

from pydantic import EmailStr, Field

from app.schemas.common import CamelModel


class SignupRequest(CamelModel):
    """Creates an Organization + its first (owner) User in one call - matches the Angular
    /auth/setup screen, now backed by a real org instead of a single local operator."""

    org_name: str = Field(min_length=2, max_length=160)
    name: str = Field(min_length=1, max_length=160)
    email: EmailStr
    password: str = Field(min_length=8, max_length=255)


class LoginRequest(CamelModel):
    email: EmailStr
    password: str


class OperatorOut(CamelModel):
    id: str
    name: str
    email: str
    role: str
    avatar_seed: str
    created_at: datetime


class OrgOut(CamelModel):
    id: str
    name: str
    slug: str
    status: str


class AuthResponse(CamelModel):
    access_token: str
    refresh_token: str
    user: OperatorOut
    organization: OrgOut


class MeResponse(CamelModel):
    user: OperatorOut
    organization: OrgOut


class RefreshRequest(CamelModel):
    refresh_token: str
