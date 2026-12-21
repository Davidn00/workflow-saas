"""AI conversation persistence and context management."""

import uuid
from datetime import UTC, datetime, timedelta
from typing import Any

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.exceptions import ApplicationError
from app.modules.assistants.models import (
    AIConversation,
    AIMessage,
)


class AIConversationService:
    """Manage user-owned conversations under organization context."""

    def __init__(
        self,
        db: Session,
        organization_id: uuid.UUID,
        user_id: uuid.UUID,
    ) -> None:
        self.db = db
        self.organization_id = organization_id
        self.user_id = user_id
        self.settings = get_settings()

    def create(
        self,
        *,
        assistant_type: str,
        locale: str,
        title: str = "New conversation",
    ) -> AIConversation:
        """Create a conversation with bounded metadata."""

        if assistant_type not in {
            "GENERAL",
            "CRM",
            "TASK",
            "APPROVALS",
        }:
            raise ApplicationError("validation_error", 422)

        if locale not in {"es", "en"}:
            raise ApplicationError("validation_error", 422)

        conversation = AIConversation(
            organization_id=self.organization_id,
            user_id=self.user_id,
            assistant_type=assistant_type,
            locale=locale,
            title=title[: self.settings.ai_max_conversation_title_length],
            expires_at=datetime.now(UTC)
            + timedelta(days=self.settings.ai_conversation_retention_days),
        )

        self.db.add(conversation)
        self.db.flush()

        return conversation

    def get_owned(
        self,
        conversation_id: uuid.UUID,
    ) -> AIConversation:
        """Resolve a conversation owned by the current user."""

        conversation = self.db.scalar(
            select(AIConversation).where(
                AIConversation.id == conversation_id,
                AIConversation.organization_id == self.organization_id,
                AIConversation.user_id == self.user_id,
                AIConversation.status == "ACTIVE",
                (
                    AIConversation.expires_at.is_(None)
                    | (AIConversation.expires_at > datetime.now(UTC))
                ),
            )
        )

        if conversation is None:
            raise ApplicationError(
                "resource_not_found",
                404,
            )

        return conversation

    def add_message(
        self,
        *,
        conversation: AIConversation,
        role: str,
        content: str,
        # dict[str, Any]: coincide con el tipo de AIMessage.citations
        # y AIMessage.metadata_json, que son JSONB.
        citations: list[dict[str, Any]] | None = None,
        metadata: dict[str, Any] | None = None,
    ) -> AIMessage:
        """Persist a message under the conversation tenant."""

        if role not in {"USER", "ASSISTANT", "SYSTEM"}:
            raise ApplicationError("validation_error", 422)

        message = AIMessage(
            organization_id=self.organization_id,
            conversation_id=conversation.id,
            role=role,
            content=content,
            citations=citations or [],
            metadata_json=metadata or {},
        )

        self.db.add(message)

        conversation.updated_at = datetime.now(UTC)

        self.db.flush()

        return message

    def get_context(
        self,
        conversation: AIConversation,
    ) -> list[AIMessage]:
        """Return the most recent bounded conversation history."""

        messages = self.db.scalars(
            select(AIMessage)
            .where(
                AIMessage.organization_id == self.organization_id,
                AIMessage.conversation_id == conversation.id,
            )
            .order_by(AIMessage.created_at.desc())
            .limit(self.settings.ai_max_conversation_messages)
        ).all()

        # The query retrieves newest first; the LLM receives chronological order.
        return list(reversed(messages))
