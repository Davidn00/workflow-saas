"""Unit tests for audit metadata sanitization."""

from app.modules.audit.service import sanitize_metadata


def test_password_and_token_are_removed():
    """Sensitive authentication fields must never be persisted."""

    result = sanitize_metadata(
        {
            "username": "employee",
            "password": "secret-password",
            "access_token": "secret-token",
            "refresh_token_hash": "secret-hash",
            "client_secret": "secret-value",
        }
    )

    assert result == {
        "username": "employee",
    }


def test_nested_secrets_are_removed():
    """Sanitization must work recursively."""

    result = sanitize_metadata(
        {
            "request": {
                "amount": 1500,
                "credentials": {
                    "password_hash": "sensitive",
                },
            }
        }
    )

    assert result == {
        "request": {
            "amount": 1500,
            "credentials": {},
        }
    }


def test_unsupported_objects_are_not_serialized():
    """Arbitrary object internals must not enter audit metadata."""

    class InternalObject:
        password = "sensitive"

    result = sanitize_metadata({"value": InternalObject()})

    assert result == {
        "value": "[UNSUPPORTED_VALUE]",
    }


def test_excessive_nesting_is_limited():
    """Deeply nested metadata must not cause unbounded recursion."""

    value = {"level": "bottom"}

    for _ in range(12):
        value = {"nested": value}

    result = sanitize_metadata(value)

    current = result

    for _ in range(8):
        current = current["nested"]

    assert current == "[MAX_DEPTH]"
