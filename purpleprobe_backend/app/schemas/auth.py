from datetime import datetime
import re

from pydantic import EmailStr, Field, field_validator

from app.schemas.common import CamelModel


class SignupRequest(CamelModel):
    """Creates an Organization + its first (owner) User in one call - matches the Angular
    /auth/setup screen, now backed by a real org instead of a single local operator."""

    org_name: str = Field(min_length=2, max_length=160)
    name: str = Field(min_length=1, max_length=160)
    email: EmailStr
    password: str = Field(min_length=12, max_length=255)  # MED-01 fix: Increased to 12 chars

    @field_validator("password")
    @classmethod
    def validate_password_strength(cls, v: str) -> str:
        """MED-01 fix: Enforce strong password policy."""
        if len(v) < 12:
            raise ValueError("Password must be at least 12 characters long")

        # Check for uppercase letter
        if not re.search(r"[A-Z]", v):
            raise ValueError("Password must contain at least one uppercase letter")

        # Check for lowercase letter
        if not re.search(r"[a-z]", v):
            raise ValueError("Password must contain at least one lowercase letter")

        # Check for digit
        if not re.search(r"[0-9]", v):
            raise ValueError("Password must contain at least one number")

        # Check for special character
        if not re.search(r"[!@#$%^&*(),.?\":{}|<>_\-+=\[\]\\\/~`]", v):
            raise ValueError("Password must contain at least one special character")

        # Check against common weak passwords
        common_passwords = {"password123", "123456789", "qwerty123", "admin123"}
        if v.lower() in common_passwords:
            raise ValueError("Password is too common. Please choose a stronger password")

        return v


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
