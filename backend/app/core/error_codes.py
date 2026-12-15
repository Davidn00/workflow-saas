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
    "invalid_credentials": {
        "en": "The supplied credentials are invalid.",
        "es": "Las credenciales proporcionadas no son válidas.",
    },
    "authentication_rate_limited": {
        "en": "Too many failed attempts. Please try again later.",
        "es": "Demasiados intentos fallidos. Inténtalo más tarde.",
    },
    "invalid_or_expired_token": {
        "en": "The token is invalid or has expired.",
        "es": "El token no es válido o ha caducado.",
    },
    "invalid_or_expired_invitation": {
        "en": "The invitation is invalid or has expired.",
        "es": "La invitación no es válida o ha caducado.",
    },
    "invalid_organization_context": {
        "en": "A valid organization context is required.",
        "es": "Se requiere un contexto de organización válido.",
    },
    "authorization_configuration_error": {
        "en": "Authorization is temporarily unavailable.",
        "es": "La configuración de autorización no está disponible.",
    },
    "task_invalid_transition": {
        "en": "The requested task status transition is not allowed.",
        "es": "La transición de estado solicitada no está permitida.",
    },
    "task_completion_requirements": {
        "en": "The task does not meet the completion requirements.",
        "es": "La tarea no cumple los requisitos para completarse.",
    },
    "task_version_conflict": {
        "en": "The task was modified by another user. Reload it and try again.",
        "es": "La tarea fue modificada por otro usuario. Recárgala e inténtalo nuevamente.",
    },
    # Workflow definitions.
    "workflow_not_editable": {
        "en": "Only draft workflows can be modified.",
        "es": "Solo se pueden modificar workflows en estado borrador.",
    },
    "workflow_invalid_definition": {
        "en": "The workflow definition is invalid.",
        "es": "La definición del workflow no es válida.",
    },
    "workflow_version_conflict": {
        "en": "The workflow was modified by another user.",
        "es": "El workflow fue modificado por otro usuario.",
    },
    # Approval requests.
    "approval_invalid_transition": {
        "en": "The requested approval transition is not allowed.",
        "es": "La transición de aprobación solicitada no está permitida.",
    },
    "approval_version_conflict": {
        "en": "The approval request was modified concurrently.",
        "es": "La solicitud de aprobación fue modificada simultáneamente.",
    },
    "approval_expired": {
        "en": "The approval request has expired.",
        "es": "La solicitud de aprobación ha caducado.",
    },
    "approval_not_current_step": {
        "en": "This approval step is not currently active.",
        "es": "Este paso de aprobación no está actualmente activo.",
    },
    "approval_not_assigned": {
        "en": "You are not the assigned approver for this step.",
        "es": "No eres el aprobador asignado a este paso.",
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
