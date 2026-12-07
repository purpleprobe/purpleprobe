"""Symmetric encryption for secrets stored at rest (LLM provider API keys). Uses Fernet (AES-128-CBC +
HMAC) with a dedicated ENCRYPTION_KEY that is separate from JWT_SECRET to allow independent rotation
and better security separation.

SECURITY: The encryption key is now separate from the JWT secret. This allows:
1. Independent rotation of JWT secrets without breaking encrypted data
2. Better security isolation between authentication and data encryption
3. Dedicated key management for sensitive data
"""
from cryptography.fernet import Fernet, InvalidToken

from app.core.config import get_settings


def _fernet() -> Fernet:
    """Get Fernet cipher using the dedicated encryption key."""
    settings = get_settings()
    # Use the dedicated encryption key (validated in Settings)
    return Fernet(settings.encryption_key.encode("utf-8"))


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
