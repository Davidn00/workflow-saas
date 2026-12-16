"""Celery notification tasks."""

import uuid
from datetime import UTC, datetime

from celery import shared_task
from sqlalchemy import select

from app.core.config import get_settings
from app.db.session import SessionLocal
from app.modules.identity.email_tokens import decrypt_email_token
from app.modules.identity.models import IdentityEmailOutbox, User
from app.modules.notifications.email import (
    EmailDeliveryError,
)
from app.modules.notifications.email import (
    send_email as smtp_send_email,
)
from app.modules.notifications.models import EmailDelivery
from app.modules.notifications.service import NotificationService
from app.modules.organizations.models import OrganizationInvitation
from app.modules.preferences.models import UserPreference

settings = get_settings()


def utc_now() -> datetime:
    """Return current UTC time."""
    return datetime.now(UTC)


def build_message_id(delivery_id: uuid.UUID) -> str:
    """Generate a stable message identifier."""

    return f"<{delivery_id}@workflow-saas.local>"


@shared_task(
    name="app.modules.notifications.tasks.send_email",
    max_retries=5,
    autoretry_for=(EmailDeliveryError, OSError),
    retry_backoff=True,
    retry_backoff_max=600,
    retry_jitter=True,
)
def send_email(event_id: str) -> dict[str, str]:
    """Send a previously registered email delivery."""

    with SessionLocal() as db:
        from app.modules.outbox.models import (
            OutboxEvent,
            ProcessedEvent,
        )

        event_uuid = uuid.UUID(event_id)

        # Lock the event so concurrent consumers cannot process it.
        event = db.scalar(select(OutboxEvent).where(OutboxEvent.id == event_uuid).with_for_update())

        if event is None:
            return {"status": "missing_event"}

        # A successfully processed event must never be sent again.
        processed = db.scalar(
            select(ProcessedEvent).where(
                ProcessedEvent.event_id == event_uuid,
                ProcessedEvent.consumer == "email_delivery",
            )
        )

        if processed is not None:
            return {"status": "already_processed"}

        delivery_id = uuid.UUID(event.payload["delivery_id"])

        delivery = db.scalar(
            select(EmailDelivery).where(EmailDelivery.id == delivery_id).with_for_update()
        )

        if delivery is None:
            return {"status": "missing_delivery"}

        if delivery.status == "SENT":
            db.add(
                ProcessedEvent(
                    event_id=event_uuid,
                    consumer="email_delivery",
                )
            )
            db.commit()

            return {"status": "already_sent"}

        delivery.status = "SENDING"
        delivery.attempts += 1

        db.commit()

        # Do not keep a database transaction open while performing
        # network I/O against an SMTP provider.
        message_id = build_message_id(delivery.id)

        try:
            with SessionLocal() as render_db:
                service = NotificationService(render_db)

                html_body = service.render_template(
                    locale=delivery.locale,
                    template_name=event.payload["template_name"],
                    context=event.payload["template_context"],
                )

            # The plain-text body is intentionally minimal.
            # Production templates should provide an accessible text
            # alternative for every email.
            text_body = f"{delivery.subject}\n\nOpen WorkFlow SaaS to view this notification."

            provider_message_id = smtp_send_email(
                recipient=delivery.recipient,
                subject=delivery.subject,
                html_body=html_body,
                text_body=text_body,
                message_id=message_id,
            )

            with SessionLocal() as final_db:
                final_delivery = final_db.get(
                    EmailDelivery,
                    delivery.id,
                )

                final_event = final_db.get(
                    OutboxEvent,
                    event_uuid,
                )

                if final_delivery is None or final_event is None:
                    raise RuntimeError("Email delivery record disappeared.")

                final_delivery.status = "SENT"
                final_delivery.sent_at = utc_now()
                final_delivery.provider_message_id = provider_message_id

                final_db.add(
                    ProcessedEvent(
                        event_id=event_uuid,
                        consumer="email_delivery",
                    )
                )

                final_db.commit()

            return {"status": "sent"}

        except Exception as exc:
            with SessionLocal() as error_db:
                failed_delivery = error_db.get(
                    EmailDelivery,
                    delivery.id,
                )

                if failed_delivery is not None:
                    failed_delivery.status = "QUEUED"
                    failed_delivery.last_error = type(exc).__name__[:1000]

                error_db.commit()

            raise


@shared_task(
    name="app.modules.notifications.tasks.process_identity_email",
    max_retries=5,
    autoretry_for=(EmailDeliveryError, OSError),
    retry_backoff=True,
    retry_backoff_max=600,
    retry_jitter=True,
)
def process_identity_email(event_id: str) -> dict[str, str]:
    """Deliver an existing encrypted identity email outbox record."""

    with SessionLocal() as db:
        from app.modules.outbox.models import (
            OutboxEvent,
            ProcessedEvent,
        )

        event_uuid = uuid.UUID(event_id)

        event = db.scalar(select(OutboxEvent).where(OutboxEvent.id == event_uuid).with_for_update())

        if event is None:
            return {"status": "missing_event"}

        if db.scalar(
            select(ProcessedEvent.id).where(
                ProcessedEvent.event_id == event_uuid,
                ProcessedEvent.consumer == "identity_email",
            )
        ):
            return {"status": "already_processed"}

        outbox_id = uuid.UUID(event.payload["identity_email_outbox_id"])

        identity_event = db.scalar(
            select(IdentityEmailOutbox).where(IdentityEmailOutbox.id == outbox_id).with_for_update()
        )

        if identity_event is None:
            return {"status": "missing_identity_event"}

        if identity_event.processed_at is not None:
            return {"status": "already_sent"}

        if identity_event.expires_at <= utc_now():
            identity_event.processed_at = utc_now()

            db.add(
                ProcessedEvent(
                    event_id=event_uuid,
                    consumer="identity_email",
                )
            )

            db.commit()

            return {"status": "expired"}

        # Obtain the recipient's current locale.
        preference = db.get(
            UserPreference,
            identity_event.user_id,
        )

        locale = preference.locale if preference else "en"

        recipient = identity_event.recipient
        purpose = identity_event.purpose

        encrypted_token = identity_event.encrypted_token

        # Load invitation data only when applicable.
        invitation_url = None

        if purpose == "organization_invitation":
            invitation = db.scalar(
                select(OrganizationInvitation).where(
                    OrganizationInvitation.encrypted_token == encrypted_token,
                )
            )

            if invitation is None:
                raise RuntimeError("Invitation record not found.")

            invitation_url = (
                f"{settings.invitation_url}?token={decrypt_email_token(encrypted_token)}"
            )

        user = db.get(User, identity_event.user_id) if identity_event.user_id is not None else None

        db.commit()

    raw_token = decrypt_email_token(encrypted_token)

    if purpose == "email_verification":
        subject = (
            "Verifica tu correo electrónico" if locale == "es" else "Verify your email address"
        )

        url = f"{settings.email_verification_url}?token={raw_token}"
        template_name = "email_verification"

    elif purpose == "password_reset":
        subject = "Recuperación de contraseña" if locale == "es" else "Password recovery"

        url = f"{settings.password_reset_url}?token={raw_token}"
        template_name = "password_reset"

    elif purpose == "organization_invitation":
        subject = "Invitación a WorkFlow SaaS" if locale == "es" else "WorkFlow SaaS invitation"

        if invitation_url is None:
            raise RuntimeError("Invitation URL was not built.")

        url = invitation_url
        template_name = "organization_invitation"

    else:
        raise RuntimeError("Unsupported identity email purpose.")

    context = {
        "recipient_name": user.full_name if user else "",
        "action_url": url,
        "application_url": settings.frontend_url,
    }

    with SessionLocal() as db:
        service = NotificationService(db)

        html_body = service.render_template(
            locale=locale,
            template_name=template_name,
            context=context,
        )

    delivery_id = uuid.uuid5(
        uuid.NAMESPACE_URL,
        f"identity-email:{outbox_id}",
    )

    provider_message_id = smtp_send_email(
        recipient=recipient,
        subject=subject,
        html_body=html_body,
        text_body=subject,
        message_id=build_message_id(delivery_id),
    )

    with SessionLocal() as db:
        identity_event = db.get(IdentityEmailOutbox, outbox_id)

        if identity_event is not None:
            identity_event.processed_at = utc_now()

        db.add(
            ProcessedEvent(
                event_id=event_uuid,
                consumer="identity_email",
            )
        )

        db.commit()

    return {
        "status": "sent",
        "message_id": provider_message_id or "",
    }


@shared_task(
    name="app.modules.notifications.tasks.process_due_reminders",
)
def process_due_reminders() -> dict[str, int]:
    """Queue reminders for tasks due within the next 24 hours."""

    from datetime import timedelta

    from app.modules.tasks.models import Task

    now = utc_now()
    deadline = now + timedelta(hours=24)

    created = 0

    with SessionLocal() as db:
        tasks = db.scalars(
            select(Task).where(
                Task.status.in_(["TODO", "IN_PROGRESS", "BLOCKED"]),
                Task.due_at > now,
                Task.due_at <= deadline,
            )
        ).all()

        service = NotificationService(db)

        for task in tasks:
            due_at = task.due_at

            if due_at is None:
                continue

            try:
                service.queue_template_email(
                    user_id=task.assigned_to_user_id,
                    organization_id=task.organization_id,
                    purpose="task_due",
                    template_name="task_due",
                    subject="Upcoming task deadline",
                    idempotency_key=f"task-due:{task.id}:{due_at.isoformat()}:24h",
                    context={
                        "recipient_name": "",
                        "task_title": task.title,
                        "due_date": due_at.isoformat(),
                        "application_url": settings.frontend_url,
                    },
                )

                created += 1

            except ValueError:
                # A missing or inactive recipient must not stop
                # reminders for unrelated tasks.
                continue

        db.commit()

    return {"queued": created}
