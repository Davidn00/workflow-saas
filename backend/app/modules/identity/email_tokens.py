"""Encryption helpers for identity email delivery."""

import base64
import hashlib

from cryptography.fernet import Fernet

from app.core.config import get_settings


def get_email_token_cipher() -> Fernet:
    """Derive a stable encryption key from the application secret."""

    settings = get_settings()

    digest = hashlib.sha256(settings.jwt_secret_key.encode("utf-8")).digest()

    key = base64.urlsafe_b64encode(digest)

    return Fernet(key)


def encrypt_email_token(token: str) -> str:
    """Encrypt a token before placing it in the email outbox."""

    encrypted = get_email_token_cipher().encrypt(token.encode("utf-8"))

    return encrypted.decode("utf-8")


def decrypt_email_token(encrypted_token: str) -> str:
    """Decrypt a token inside the trusted notification worker."""

    decrypted = get_email_token_cipher().decrypt(encrypted_token.encode("utf-8"))

    return decrypted.decode("utf-8")
