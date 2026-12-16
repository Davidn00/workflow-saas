"""Tests for encrypted email token handling."""

from cryptography.fernet import Fernet

from app.modules.identity.email_tokens import (
    decrypt_email_token,
    encrypt_email_token,
)


def test_email_token_encryption_roundtrip(monkeypatch):
    """Encrypted tokens must recover the original value."""

    key = Fernet.generate_key().decode()

    monkeypatch.setenv("EMAIL_TOKEN_ENCRYPTION_KEY", key)

    from app.core.config import get_settings

    get_settings.cache_clear()

    try:
        original = "sensitive-verification-token"

        encrypted = encrypt_email_token(original)

        assert encrypted != original
        assert decrypt_email_token(encrypted) == original

    finally:
        get_settings.cache_clear()


def test_encrypted_token_is_not_plaintext(monkeypatch):
    """Plaintext tokens must never be persisted directly."""

    monkeypatch.setenv(
        "EMAIL_TOKEN_ENCRYPTION_KEY",
        Fernet.generate_key().decode(),
    )

    from app.core.config import get_settings

    get_settings.cache_clear()

    try:
        token = "another-sensitive-token"

        encrypted = encrypt_email_token(token)

        assert token not in encrypted

    finally:
        get_settings.cache_clear()
