"""Stable application error codes and localized messages."""

from typing import Literal

Locale = Literal["en", "es"]

ERROR_MESSAGES: dict[str, dict[Locale, str]] = {
    "internal_error": {
        "en": "An unexpected error occurred.",
        "es": "Ha ocurrido un error inesperado.",
    },
    "validation_error": {
        "en": "The request contains invalid data.",
        "es": "La solicitud contiene datos no válidos.",
    },
    "resource_not_found": {
        "en": "The requested resource was not found.",
        "es": "No se encontró el recurso solicitado.",
    },
    "authentication_required": {
        "en": "Authentication is required.",
        "es": "Se requiere autenticación.",
    },
    "permission_denied": {
        "en": "You do not have permission to perform this action.",
        "es": "No tienes permiso para realizar esta acción.",
    },
    "resource_conflict": {
        "en": "The request conflicts with the current resource state.",
        "es": "La solicitud entra en conflicto con el estado actual del recurso.",
    },
    "service_not_ready": {
        "en": "The service is temporarily unavailable.",
        "es": "El servicio no está disponible temporalmente.",
    },
    "application_error": {
        "en": "The request could not be processed.",
        "es": "No se pudo procesar la solicitud.",
    },
}


def resolve_locale(accept_language: str | None) -> Locale:
    """Resolve a supported locale from the Accept-Language header."""

    if not accept_language:
        return "en"

    normalized = accept_language.lower()

    # Prefer Spanish if it appears before English in the header.
    first_supported: tuple[int, Locale] | None = None

    for language in normalized.split(","):
        language_tag = language.split(";")[0].strip()
        language_tag = language_tag.replace("_", "-")
        language_code = language_tag.split("-")[0]

        if language_code in {"en", "es"}:
            locale: Locale = "es" if language_code == "es" else "en"
            candidate: tuple[int, Locale] = (
                normalized.find(language),
                locale,
            )

            if first_supported is None or candidate[0] < first_supported[0]:
                first_supported = candidate

    return first_supported[1] if first_supported else "en"


def get_error_message(code: str, locale: Locale) -> str:
    """Return a localized message for a stable error code."""

    messages = ERROR_MESSAGES.get(code)

    if messages is None:
        messages = ERROR_MESSAGES["application_error"]

    return messages[locale]
