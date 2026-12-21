"""Human confirmation workflow for AI-proposed actions."""

import hashlib
import json
import uuid
from datetime import UTC, datetime, timedelta
from typing import Any

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.exceptions import ApplicationError
from app.modules.assistants.models import AIActionProposal
from app.modules.audit.service import AuditService


class AIProposalService:
    """Create and confirm proposals without autonomous writes."""

    def __init__(
        self,
        db: Session,
        organization_id: uuid.UUID,
        actor_user_id: uuid.UUID,
    ) -> None:
        self.db = db
        self.organization_id = organization_id
        self.actor_user_id = actor_user_id
        self.settings = get_settings()

    def create(
        self,
        *,
        conversation_id: uuid.UUID,
        assistant_type: str,
        action_type: str,
        payload: dict[str, Any],
    ) -> AIActionProposal:
        """Persist a validated draft without executing it."""

        canonical = json.dumps(
            payload,
            sort_keys=True,
            default=str,
            separators=(",", ":"),
        )

        # This key deduplicates identical pending proposals.
        digest = hashlib.sha256(
            (str(conversation_id) + action_type + canonical).encode()
        ).hexdigest()

        idempotency_key = digest[:100]

        existing = self.db.scalar(
            select(AIActionProposal).where(
                AIActionProposal.organization_id == self.organization_id,
                AIActionProposal.idempotency_key == idempotency_key,
            )
        )

        if existing is not None:
            return existing

        proposal = AIActionProposal(
            organization_id=self.organization_id,
            conversation_id=conversation_id,
            actor_user_id=self.actor_user_id,
            assistant_type=assistant_type,
            action_type=action_type,
            payload=payload,
            status="PENDING",
            idempotency_key=idempotency_key,
            expires_at=datetime.now(UTC)
            + timedelta(minutes=self.settings.ai_action_proposal_expiration_minutes),
        )

        self.db.add(proposal)
        self.db.flush()

        AuditService(
            self.db,
            self.organization_id,
        ).record(
            actor_user_id=self.actor_user_id,
            action="AI_ACTION_PROPOSED",
            resource_type="ai_action_proposal",
            resource_id=proposal.id,
            metadata={
                "assistant_type": assistant_type,
                "action_type": action_type,
                "conversation_id": conversation_id,
            },
        )

        return proposal

    def confirm(
        self,
        *,
        proposal_id: uuid.UUID,
        execute_handler: Any,
        permission_checker: Any,
    ) -> AIActionProposal:
        """Lock, authorize and execute a confirmed proposal exactly once."""

        proposal = self.db.scalar(
            select(AIActionProposal)
            .where(
                AIActionProposal.id == proposal_id,
                AIActionProposal.organization_id == self.organization_id,
                AIActionProposal.actor_user_id == self.actor_user_id,
            )
            .with_for_update()
        )

        if proposal is None:
            raise ApplicationError("resource_not_found", 404)

        now = datetime.now(UTC)

        if proposal.status != "PENDING":
            raise ApplicationError("resource_conflict", 409)

        if proposal.expires_at <= now:
            proposal.status = "EXPIRED"
            self.db.flush()
            raise ApplicationError("ai_proposal_expired", 409)

        # Authorization is re-evaluated at confirmation time.
        if not permission_checker(proposal.action_type):
            raise ApplicationError("permission_denied", 403)

        proposal.status = "CONFIRMED"
        proposal.confirmed_at = now

        # The handler must call an existing domain service.
        # It must not execute model-generated SQL or arbitrary code.
        result = execute_handler(proposal.payload)

        proposal.status = "EXECUTED"
        proposal.executed_at = datetime.now(UTC)
        proposal.result_resource_id = result.id

        AuditService(
            self.db,
            self.organization_id,
        ).record(
            actor_user_id=self.actor_user_id,
            action="AI_ACTION_EXECUTED",
            resource_type=proposal.action_type,
            resource_id=result.id,
            metadata={
                "proposal_id": proposal.id,
                "conversation_id": proposal.conversation_id,
                "assistant_type": proposal.assistant_type,
            },
            correlation_id=proposal.id,
        )

        self.db.flush()

        return proposal
