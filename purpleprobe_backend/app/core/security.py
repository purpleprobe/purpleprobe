"""Password hashing + JWT issuance/verification. JWT payload carries both the user id and org id, so
every authenticated request knows its tenant without a second lookup - see app/api/deps.py."""
from datetime import datetime, timedelta, timezone
from typing import Any, Literal

import jwt
from passlib.context import CryptContext

from app.core.config import get_settings

settings = get_settings()
pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")

TokenType = Literal["access", "refresh"]


def hash_password(password: str) -> str:
    return pwd_context.hash(password)


def verify_password(password: str, hashed: str) -> bool:
    return pwd_context.verify(password, hashed)


def create_token(*, user_id: str, org_id: str, token_type: TokenType = "access") -> str:
    now = datetime.now(timezone.utc)
    if token_type == "access":
        expires = now + timedelta(minutes=settings.access_token_expire_minutes)
    else:
        expires = now + timedelta(days=settings.refresh_token_expire_days)
    payload = {
        "sub": user_id,
        "org": org_id,
        "type": token_type,
        "iat": now,
        "exp": expires,
    }
    return jwt.encode(payload, settings.jwt_secret, algorithm=settings.jwt_algorithm)


def decode_token(token: str) -> dict[str, Any]:
    """Raises jwt.PyJWTError on anything wrong (expired, bad signature, malformed)."""
    return jwt.decode(token, settings.jwt_secret, algorithms=[settings.jwt_algorithm])
