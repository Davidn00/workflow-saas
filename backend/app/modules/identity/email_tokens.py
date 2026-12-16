"""Encryption utilities for sensitive email tokens."""

import base64
import hashlib

from cryptography.fernet import Fernet, InvalidToken

from app.core.config import get_settings


def get_fernet() -> Fernet:
    """Create the encryption primitive from a dedicated secret."""

    settings = get_settings()

    if settings.email_token_encryption_key:
        key = settings.email_token_encryption_key.encode("utf-8")

    elif settings.environment == "development":
        # Development fallback only.
        # Production must use a dedicated environment-managed key.
        digest = hashlib.sha256(settings.jwt_secret_key.encode("utf-8")).digest()

        key = base64.urlsafe_b64encode(digest)

    else:
        raise RuntimeError("Email token encryption key is not configured.")

    try:
        return Fernet(key)

    except (ValueError, TypeError) as exc:
        raise RuntimeError("Invalid email token encryption key.") from exc


def encrypt_email_token(token: str) -> str:
    """Encrypt a plaintext token before database persistence."""

    return get_fernet().encrypt(token.encode("utf-8")).decode("utf-8")


def decrypt_email_token(encrypted_token: str) -> str:
    """Decrypt a token only inside the authorized email worker."""

    try:
        return get_fernet().decrypt(encrypted_token.encode("utf-8")).decode("utf-8")

    except (InvalidToken, ValueError) as exc:
        raise RuntimeError("Unable to decrypt the stored email token.") from exc
