"""Symmetric encryption for secrets stored at rest (LLM provider API keys). Uses Fernet (AES-128-CBC +
HMAC) keyed from JWT_SECRET so there's one secret to manage in dev; in production set a dedicated,
randomly-generated SECRET_ENCRYPTION_KEY env var instead (see Settings) so rotating the JWT secret
doesn't also break decryption of stored keys.
"""
import base64
import hashlib

from cryptography.fernet import Fernet, InvalidToken

from app.core.config import get_settings


def _fernet() -> Fernet:
    settings = get_settings()
    # Derive a valid 32-byte urlsafe-base64 Fernet key from whatever secret is configured.
    digest = hashlib.sha256(settings.jwt_secret.encode("utf-8")).digest()
    return Fernet(base64.urlsafe_b64encode(digest))


def encrypt_secret(plaintext: str) -> str:
    return _fernet().encrypt(plaintext.encode("utf-8")).decode("utf-8")


def decrypt_secret(ciphertext: str) -> str | None:
    try:
        return _fernet().decrypt(ciphertext.encode("utf-8")).decode("utf-8")
    except (InvalidToken, ValueError):
        return None


def mask_secret(plaintext: str) -> str:
    """"...a3f2" style mask for display, matching the Angular LlmProfile.keyMasked field."""
    if len(plaintext) <= 4:
        return "...." + plaintext
    return "..." + plaintext[-4:]
