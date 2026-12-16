"""SMTP adapter for transactional email delivery.

The adapter uses Python's standard library.
SMTP credentials are read exclusively from environment settings.
"""

import smtplib
import ssl
from email.message import EmailMessage

from app.core.config import get_settings

settings = get_settings()


class EmailDeliveryError(Exception):
    """Raised when the SMTP provider rejects or cannot deliver a message."""


def send_email(
    *,
    recipient: str,
    subject: str,
    html_body: str,
    text_body: str,
    message_id: str,
) -> str | None:
    """Send one transactional email through SMTP."""

    if not settings.email_enabled:
        raise EmailDeliveryError("Email delivery is disabled.")

    if not settings.smtp_host or not settings.email_from_address:
        raise EmailDeliveryError("SMTP configuration is incomplete.")

    message = EmailMessage()

    message["From"] = f"{settings.email_from_name} <{settings.email_from_address}>"
    message["To"] = recipient
    message["Subject"] = subject

    # Stable Message-ID helps mail systems identify duplicate deliveries.
    message["Message-ID"] = message_id

    message.set_content(text_body)
    message.add_alternative(html_body, subtype="html")

    try:
        if settings.smtp_use_tls:
            context = ssl.create_default_context()

            with smtplib.SMTP(
                settings.smtp_host,
                settings.smtp_port,
                timeout=20,
            ) as server:
                server.ehlo()
                server.starttls(context=context)
                server.ehlo()

                if settings.smtp_username and settings.smtp_password:
                    server.login(
                        settings.smtp_username,
                        settings.smtp_password,
                    )

                server.send_message(message)

        else:
            # Plain SMTP is permitted only for explicitly configured
            # local development infrastructure.
            if settings.environment == "production":
                raise EmailDeliveryError("Unencrypted SMTP is forbidden in production.")

            with smtplib.SMTP(
                settings.smtp_host,
                settings.smtp_port,
                timeout=20,
            ) as server:
                if settings.smtp_username and settings.smtp_password:
                    server.login(
                        settings.smtp_username,
                        settings.smtp_password,
                    )

                server.send_message(message)
        return message_id

    except (OSError, smtplib.SMTPException) as exc:
        # Never expose SMTP credentials or the complete message.
        raise EmailDeliveryError(f"SMTP delivery failed: {type(exc).__name__}") from exc
