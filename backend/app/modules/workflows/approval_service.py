"""Transactional approval request and decision engine.

This service implements:
- Published workflow version snapshots.
- Sequential approval execution.
- Active membership validation.
- Approval and rejection decisions.
- Cancellation and expiration.
- Optimistic concurrency and transactional locking.
- Atomic audit event creation.
"""

import uuid
from datetime import UTC, datetime
from typing import Any

from sqlalchemy import or_, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session
from sqlalchemy.orm.exc import StaleDataError

from app.core.exceptions import ApplicationError
from app.modules.audit.service import AuditService
from app.modules.authorization.models import Role
from app.modules.notifications.service import NotificationService
from app.modules.organizations.models import Membership
from app.modules.workflows.conditions import evaluate_condition
from app.modules.workflows.models import (
    ApprovalDecision,
    ApprovalRequest,
    ApprovalStep,
    Workflow,
    WorkflowVersion,
)
from app.modules.workflows.schemas import WorkflowDefinition
from app.modules.workflows.service import MANAGEMENT_ROLES, validate_active_approver


def utc_now() -> datetime:
    """Return the current timezone-aware UTC timestamp."""
    return datetime.now(UTC)


class ApprovalService:
    """Business operations for approval requests."""

    def __init__(
        self,
        db: Session,
        organization_id: uuid.UUID,
        actor_id: uuid.UUID,
    ) -> None:
        self.db = db
        self.organization_id = organization_id
        self.actor_id = actor_id

        # Resolve the actor's role inside the active organization.
        self.actor_role = self._get_actor_role()

    # --------------------------------------------------------------
    # Authorization
    # --------------------------------------------------------------

    def _get_actor_role(self) -> str:
        """Resolve the actor's current active organization role."""

        role_code = self.db.scalar(
            select(Role.code)
            .join(
                Membership,
                Membership.role_id == Role.id,
            )
            .where(
                Membership.organization_id == self.organization_id,
                Membership.user_id == self.actor_id,
                Membership.status == "ACTIVE",
            )
        )

        if role_code is None:
            raise ApplicationError(
                "permission_denied",
                403,
            )

        return role_code

    def _is_manager(self) -> bool:
        """Check whether the actor has an organizational management role."""
        return self.actor_role in MANAGEMENT_ROLES

    def _ensure_active_member(
        self,
        user_id: uuid.UUID,
    ) -> None:
        """Require an active membership in the current organization."""

        validate_active_approver(
            self.db,
            self.organization_id,
            user_id,
        )

    def _ensure_request_access(
        self,
        request: ApprovalRequest,
    ) -> None:
        """Allow managers and users directly involved in the request."""

        if self._is_manager():
            return

        if request.requester_user_id == self.actor_id:
            return

        assigned = self.db.scalar(
            select(ApprovalStep.id)
            .where(
                ApprovalStep.organization_id == self.organization_id,
                ApprovalStep.request_id == request.id,
                ApprovalStep.approver_user_id == self.actor_id,
            )
            .limit(1)
        )

        if assigned is None:
            raise ApplicationError(
                "permission_denied",
                403,
            )

    # --------------------------------------------------------------
    # Tenant-scoped retrieval
    # --------------------------------------------------------------

    def _get_request(
        self,
        request_id: uuid.UUID,
        *,
        lock: bool = False,
    ) -> ApprovalRequest:
        """Retrieve an approval request inside the active organization."""

        statement = select(ApprovalRequest).where(
            ApprovalRequest.id == request_id,
            ApprovalRequest.organization_id == self.organization_id,
        )

        if lock:
            statement = statement.with_for_update()

        request = self.db.scalar(statement)

        if request is None:
            raise ApplicationError(
                "resource_not_found",
                404,
            )

        return request

    # --------------------------------------------------------------
    # Transaction helpers
    # --------------------------------------------------------------

    def _commit(self) -> None:
        """Commit business changes and audit events atomically."""

        try:
            self.db.commit()

        except StaleDataError:
            self.db.rollback()

            raise ApplicationError(
                "approval_version_conflict",
                409,
            ) from None

        except IntegrityError:
            self.db.rollback()

            # The unique decision constraint also protects against
            # duplicate decisions at database level.
            raise ApplicationError(
                "approval_invalid_transition",
                409,
            ) from None

    def _audit(
        self,
        action: str,
        resource_id: uuid.UUID,
        metadata: dict[str, Any] | None = None,
        outcome: str = "SUCCESS",
    ) -> None:
        """Append an event to the current business transaction."""

        AuditService(
            self.db,
            self.organization_id,
        ).record(
            actor_user_id=self.actor_id,
            action=action,
            resource_type="approval_request",
            resource_id=resource_id,
            outcome=outcome,
            metadata=metadata,
        )

    def _audit_failure(
        self,
        request_id: uuid.UUID,
        reason: str,
        metadata: dict[str, Any] | None = None,
    ) -> None:
        """Persist a rejected approval attempt independently."""

        try:
            self._audit(
                "APPROVAL_DECISION_DENIED",
                request_id,
                {
                    "reason": reason,
                    **(metadata or {}),
                },
                outcome="FAILURE",
            )

            # This is an independent security event. It must survive
            # the exception raised by the rejected business operation.
            self.db.commit()

        except Exception:
            # A failure to record the security event must not replace
            # the original authorization or concurrency error.
            self.db.rollback()

    # --------------------------------------------------------------
    # Request creation
    # --------------------------------------------------------------

    def create_request(
        self,
        data: dict[str, Any],
    ) -> ApprovalRequest:
        """Instantiate a request from an immutable published version."""

        self._ensure_active_member(self.actor_id)

        workflow_version_id = data["workflow_version_id"]

        published_version = self.db.scalar(
            select(WorkflowVersion).where(
                WorkflowVersion.id == workflow_version_id,
                WorkflowVersion.organization_id == self.organization_id,
            )
        )

        # Validate existence before dereferencing the version.
        if published_version is None:
            raise ApplicationError(
                "resource_not_found",
                404,
            )

        # An archived workflow cannot originate new requests.
        # Previously published versions remain available for historical
        # requests and for workflows that are currently being revised.
        workflow = self.db.scalar(
            select(Workflow).where(
                Workflow.id == published_version.workflow_id,
                Workflow.organization_id == self.organization_id,
            )
        )

        if workflow is None or workflow.status == "ARCHIVED":
            raise ApplicationError(
                "resource_conflict",
                409,
            )

        expires_at = data.get("expires_at")

        if expires_at is not None:
            # Ambiguous local datetimes are rejected explicitly.
            if expires_at.tzinfo is None or expires_at <= utc_now():
                raise ApplicationError(
                    "validation_error",
                    422,
                )

        # Validate the immutable snapshot before instantiating steps.
        try:
            definition = WorkflowDefinition.model_validate(
                {
                    "steps": published_version.definition_snapshot["steps"],
                }
            )

        except Exception:
            raise ApplicationError(
                "workflow_invalid_definition",
                422,
            ) from None

        payload = data.get("payload", {})

        if not isinstance(payload, dict):
            raise ApplicationError(
                "validation_error",
                422,
            )

        request = ApprovalRequest(
            organization_id=self.organization_id,
            workflow_version_id=published_version.id,
            requester_user_id=self.actor_id,
            title=data["title"],
            description=data.get("description"),
            payload=payload,
            status="PENDING",
            current_step_index=0,
            expires_at=expires_at,
            version=1,
        )

        self.db.add(request)
        self.db.flush()

        active_steps: list[ApprovalStep] = []

        for index, definition_step in enumerate(definition.steps):
            approver_id = definition_step.approver_user_id

            # Revalidate all approvers at request creation.
            # A previously valid approver may have been suspended.
            self._ensure_active_member(approver_id)

            condition_result = evaluate_condition(
                definition_step.condition,
                payload,
            )

            step = ApprovalStep(
                organization_id=self.organization_id,
                request_id=request.id,
                step_index=index,
                name=definition_step.name,
                approver_user_id=approver_id,
                status="PENDING" if condition_result else "SKIPPED",
                condition_result=condition_result,
                activated_at=None,
                completed_at=None if condition_result else utc_now(),
            )

            self.db.add(step)

            if condition_result:
                active_steps.append(step)

        if active_steps:
            # Activate only the first applicable step.
            first_step = active_steps[0]

            request.current_step_index = first_step.step_index
            first_step.activated_at = utc_now()

        else:
            # All steps were skipped by their conditions.
            # There is no pending approval work.
            request.status = "APPROVED"
            request.completed_at = utc_now()

        self._audit(
            "APPROVAL_REQUEST_CREATED",
            request.id,
            {
                "workflow_version_id": str(published_version.id),
                "workflow_version_number": published_version.version_number,
                "steps_created": len(definition.steps),
                "applicable_steps": len(active_steps),
            },
        )

        self._commit()
        self.db.refresh(request)

        return request

    # --------------------------------------------------------------
    # Request retrieval
    # --------------------------------------------------------------

    def get_request(
        self,
        request_id: uuid.UUID,
    ) -> ApprovalRequest:
        """Retrieve an approval request after resource authorization."""

        request = self._get_request(request_id)

        self._ensure_request_access(request)

        return request

    def get_steps(
        self,
        request_id: uuid.UUID,
    ) -> list[ApprovalStep]:
        """Retrieve the sequential steps of an authorized request."""

        request = self._get_request(request_id)

        self._ensure_request_access(request)

        return list(
            self.db.scalars(
                select(ApprovalStep)
                .where(
                    ApprovalStep.organization_id == self.organization_id,
                    ApprovalStep.request_id == request.id,
                )
                .order_by(ApprovalStep.step_index)
            ).all()
        )

    def get_decisions(
        self,
        request_id: uuid.UUID,
    ) -> list[ApprovalDecision]:
        """Retrieve the chronological decisions of an authorized request."""

        request = self._get_request(request_id)

        self._ensure_request_access(request)

        return list(
            self.db.scalars(
                select(ApprovalDecision)
                .where(
                    ApprovalDecision.organization_id == self.organization_id,
                    ApprovalDecision.request_id == request.id,
                )
                .order_by(
                    ApprovalDecision.created_at,
                    ApprovalDecision.id,
                )
            ).all()
        )

    def list_requests(
        self,
        status: str | None = None,
    ) -> list[ApprovalRequest]:
        """List requests visible to the current organization actor."""

        statement = select(ApprovalRequest).where(
            ApprovalRequest.organization_id == self.organization_id,
        )

        if status is not None:
            statement = statement.where(
                ApprovalRequest.status == status,
            )

        if not self._is_manager():
            # Members see requests they created or have been assigned to.
            involved = select(ApprovalStep.request_id).where(
                ApprovalStep.organization_id == self.organization_id,
                ApprovalStep.approver_user_id == self.actor_id,
            )

            statement = statement.where(
                or_(
                    ApprovalRequest.requester_user_id == self.actor_id,
                    ApprovalRequest.id.in_(involved),
                )
            )

        statement = statement.order_by(
            ApprovalRequest.created_at.desc(),
            ApprovalRequest.id,
        )

        return list(self.db.scalars(statement).all())

    # --------------------------------------------------------------
    # Expiration
    # --------------------------------------------------------------

    def _expire_request(
        self,
        request: ApprovalRequest,
    ) -> None:
        """Mark an expired pending request as cancelled."""

        request.status = "CANCELLED"
        request.cancelled_at = utc_now()
        request.cancellation_reason = "Expired"

        pending_steps = self.db.scalars(
            select(ApprovalStep).where(
                ApprovalStep.organization_id == self.organization_id,
                ApprovalStep.request_id == request.id,
                ApprovalStep.status == "PENDING",
            )
        ).all()

        for step in pending_steps:
            step.status = "SKIPPED"
            step.completed_at = utc_now()

        self._audit(
            "APPROVAL_REQUEST_EXPIRED",
            request.id,
            {
                "previous_status": "PENDING",
                "new_status": "CANCELLED",
            },
        )

        self._commit()

    def _ensure_not_expired(
        self,
        request: ApprovalRequest,
    ) -> None:
        """Prevent decisions on expired requests."""

        expires_at = request.expires_at

        if expires_at is None:
            return

        # SQLite may return naive datetime values even when the column
        # is configured with timezone=True.
        if expires_at.tzinfo is None:
            expires_at = expires_at.replace(tzinfo=UTC)

        if expires_at > utc_now():
            return

        self._expire_request(request)

        raise ApplicationError(
            "approval_expired",
            409,
        )

    # --------------------------------------------------------------
    # Approval and rejection
    # --------------------------------------------------------------

    def decide(
        self,
        request_id: uuid.UUID,
        *,
        decision: str,
        comment: str | None,
        expected_version: int,
    ) -> ApprovalRequest:
        """Execute an authorized decision on the active approval step."""

        if decision not in {"APPROVED", "REJECTED"}:
            raise ApplicationError(
                "validation_error",
                422,
            )

        request = self._get_request(
            request_id,
            lock=True,
        )

        # Do not reveal the request state to users unrelated to it.
        self._ensure_request_access(request)

        if request.status != "PENDING":
            self._audit_failure(
                request.id,
                "REQUEST_NOT_PENDING",
                {"current_status": request.status},
            )

            raise ApplicationError(
                "approval_invalid_transition",
                409,
            )

        self._ensure_not_expired(request)

        if request.version != expected_version:
            self._audit_failure(
                request.id,
                "VERSION_CONFLICT",
                {
                    "expected_version": expected_version,
                    "current_version": request.version,
                },
            )

            raise ApplicationError(
                "approval_version_conflict",
                409,
            )

        # Locate only the currently active step.
        current_step = self.db.scalar(
            select(ApprovalStep)
            .where(
                ApprovalStep.organization_id == self.organization_id,
                ApprovalStep.request_id == request.id,
                ApprovalStep.step_index == request.current_step_index,
                ApprovalStep.status == "PENDING",
            )
            .with_for_update()
        )

        if current_step is None:
            raise ApplicationError(
                "approval_not_current_step",
                409,
            )

        # Being a manager or holding the general approval permission
        # does not bypass the assigned approver requirement.
        if current_step.approver_user_id != self.actor_id:
            self._audit_failure(
                request.id,
                "UNASSIGNED_APPROVER",
                {
                    "step_id": str(current_step.id),
                    "step_index": current_step.step_index,
                },
            )

            raise ApplicationError(
                "approval_not_assigned",
                403,
            )

        self._ensure_active_member(self.actor_id)

        # A database uniqueness constraint provides an additional
        # defense against repeated decisions by the same actor.
        record = ApprovalDecision(
            organization_id=self.organization_id,
            request_id=request.id,
            step_id=current_step.id,
            actor_user_id=self.actor_id,
            decision=decision,
            comment=comment,
        )

        self.db.add(record)

        current_step.status = decision
        current_step.completed_at = utc_now()

        if decision == "REJECTED":
            # Rejection terminates the entire request.
            request.status = "REJECTED"
            request.completed_at = utc_now()

            remaining_steps = self.db.scalars(
                select(ApprovalStep).where(
                    ApprovalStep.organization_id == self.organization_id,
                    ApprovalStep.request_id == request.id,
                    ApprovalStep.step_index > current_step.step_index,
                    ApprovalStep.status == "PENDING",
                )
            ).all()

            for step in remaining_steps:
                step.status = "SKIPPED"
                step.completed_at = utc_now()

        else:
            # Find the next applicable sequential step.
            next_step = self.db.scalar(
                select(ApprovalStep)
                .where(
                    ApprovalStep.organization_id == self.organization_id,
                    ApprovalStep.request_id == request.id,
                    ApprovalStep.step_index > current_step.step_index,
                    ApprovalStep.status == "PENDING",
                    ApprovalStep.condition_result.is_(True),
                )
                .order_by(ApprovalStep.step_index)
                .limit(1)
                .with_for_update()
            )

            if next_step is not None:
                request.current_step_index = next_step.step_index
                next_step.activated_at = utc_now()

            else:
                # No applicable pending step remains.
                request.status = "APPROVED"
                request.completed_at = utc_now()

        self._audit(
            "APPROVAL_DECISION_RECORDED",
            request.id,
            {
                "step_id": str(current_step.id),
                "step_index": current_step.step_index,
                "decision": decision,
                "new_request_status": request.status,
            },
        )
        # Notify the requester when the approval reaches a terminal state.
        if request.status in {"APPROVED", "REJECTED"}:
            NotificationService(self.db).queue_template_email(
                user_id=request.requester_user_id,
                organization_id=self.organization_id,
                purpose="approval_decision",
                template_name="approval_decision",
                subject="Approval decision",
                idempotency_key=(f"approval-decision:{request.id}:{request.version + 1}"),
                context={
                    "recipient_name": "",
                    "request_title": request.title,
                    "decision": request.status,
                    "application_url": "http://localhost:5173",
                },
            )
        self._commit()
        self.db.refresh(request)

        return request

    # --------------------------------------------------------------
    # Cancellation
    # --------------------------------------------------------------

    def cancel_request(
        self,
        request_id: uuid.UUID,
        *,
        reason: str,
        expected_version: int,
    ) -> ApprovalRequest:
        """Cancel a pending request by its requester or a manager."""

        request = self._get_request(
            request_id,
            lock=True,
        )

        # Authorize first so unrelated users learn nothing about the state.
        # Requesters may cancel their own requests.
        # Managers may cancel any pending request in their organization.
        if request.requester_user_id != self.actor_id and not self._is_manager():
            raise ApplicationError(
                "permission_denied",
                403,
            )

        if request.status != "PENDING":
            raise ApplicationError(
                "approval_invalid_transition",
                409,
            )

        self._ensure_not_expired(request)

        if request.version != expected_version:
            raise ApplicationError(
                "approval_version_conflict",
                409,
            )

        request.status = "CANCELLED"
        request.cancelled_at = utc_now()
        request.cancellation_reason = reason

        pending_steps = self.db.scalars(
            select(ApprovalStep).where(
                ApprovalStep.organization_id == self.organization_id,
                ApprovalStep.request_id == request.id,
                ApprovalStep.status == "PENDING",
            )
        ).all()

        for step in pending_steps:
            step.status = "SKIPPED"
            step.completed_at = utc_now()

        self._audit(
            "APPROVAL_REQUEST_CANCELLED",
            request.id,
            {
                "reason": reason,
                "cancelled_by": str(self.actor_id),
            },
        )

        self._commit()
        self.db.refresh(request)

        return request
