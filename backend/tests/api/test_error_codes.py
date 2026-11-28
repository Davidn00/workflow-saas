
"""Unit tests for error localization."""

from app.core.error_codes import get_error_message, resolve_locale


def test_resolve_spanish_locale() -> None:
    assert resolve_locale("es-MX,es;q=0.9,en;q=0.8") == "es"


def test_resolve_english_locale() -> None:
    assert resolve_locale("en-US,en;q=0.9,es;q=0.8") == "en"


def test_unsupported_locale_defaults_to_english() -> None:
    assert resolve_locale("fr-FR,fr;q=0.9") == "en"


def test_missing_locale_defaults_to_english() -> None:
    assert resolve_locale(None) == "en"


def test_error_message_is_localized() -> None:
    assert get_error_message("validation_error", "en") == (
        "The request contains invalid data."
    )

    assert get_error_message("validation_error", "es") == (
        "La solicitud contiene datos no válidos."
    )
