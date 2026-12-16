"""Notification application services and template rendering."""

import uuid
from pathlib import Path
from typing import Any

from jinja2 import ( 
    Environment,
    FileSystemLoader,
    select_autoescape,
)
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.modules.identity.models import User
from app.modules.notifications.models import EmailDelivery
from app.modules.outbox.service import OutboxService
from app.modules.preferences.models import UserPreference

TEMPLATE_DIRECTORY = Path(__file__).parent / "templates"

template_environment = Environment(
    loader=FileSystemLoader(str(TEMPLATE_DIRECTORY)),
    autoescape=select_autoescape(["html", "xml"]),
)


class NotificationService:
    """Prepare and persist transactional email deliveries."""

    def __init__(self, db: Session) -> None:
        self.db = db

    def get_user_locale(self, user_id: uuid.UUID | None) -> str:
        """Resolve the recipient's preferred language."""

        if user_id is None:
            return "en"

        preference = self.db.get(UserPreference, user_id)

        return preference.locale if preference else "en"

    def render_template(
        self,
        *,
        locale: str,
        template_name: str,
        context: dict[str, Any],
    ) -> str:
        """Render a localized HTML template."""

        if locale not in {"es", "en"}:
            locale = "en"

        template = template_environment.get_template(f"{locale}/{template_name}.html")

        return template.render(**context)

    def create_delivery(
        self,
        *,
        user_id: uuid.UUID | None,
        organization_id: uuid.UUID | None,
        recipient: str,
        purpose: str,
        idempotency_key: str,
        subject: str,
        locale: str,
    ) -> EmailDelivery:
        """Create a delivery record without sending email synchronously."""

        existing = self.db.scalar(
            select(EmailDelivery).where(
                EmailDelivery.idempotency_key == idempotency_key,
            )
        )

        if existing is not None:
            return existing

        delivery = EmailDelivery(
            user_id=user_id,
            organization_id=organization_id,
            recipient=recipient,
            purpose=purpose,
            idempotency_key=idempotency_key,
            locale=locale,
            subject=subject,
            status="QUEUED",
            attempts=0,
        )

        self.db.add(delivery)

        return delivery

    def queue_template_email(
        self,
        *,
        user_id: uuid.UUID,
        organization_id: uuid.UUID | None,
        purpose: str,
        template_name: str,
        subject: str,
        idempotency_key: str,
        context: dict[str, Any],
    ) -> EmailDelivery:
        """Register an email and its delivery event atomically."""

        # Resolve the recipient from the trusted user record.
        user = self.db.get(User, user_id)

        if user is None or not user.is_active:
            raise ValueError("Email recipient is unavailable.")

        locale = self.get_user_locale(user_id)

        delivery = self.db.scalar(
            select(EmailDelivery).where(
                EmailDelivery.idempotency_key == idempotency_key,
            )
        )

        if delivery is not None:
            return delivery

        delivery = EmailDelivery(
            user_id=user.id,
            organization_id=organization_id,
            recipient=user.email,
            purpose=purpose,
            locale=locale,
            subject=subject,
            idempotency_key=idempotency_key,
            status="QUEUED",
        )

        self.db.add(delivery)
        self.db.flush()

        # The email delivery and the dispatch event share the caller's
        # database transaction.
        OutboxService(self.db).enqueue(
            event_type="EMAIL_REQUESTED",
            deduplication_key=f"email-delivery:{delivery.id}",
            organization_id=organization_id,
            payload={
                "delivery_id": str(delivery.id),
                "template_name": template_name,
                "template_context": context,
            },
        )

        return delivery
