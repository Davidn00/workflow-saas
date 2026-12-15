"""Application services for workflow definitions and publication.

The service owns workflow validation, organization isolation,
draft management, immutable version creation, and concurrency.
"""

import uuid
from typing import Any

from pydantic import ValidationError
from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session
from sqlalchemy.orm.exc import StaleDataError

from app.core.exceptions import ApplicationError
from app.modules.audit.service import AuditService
from app.modules.organizations.models import Membership
from app.modules.workflows.models import Workflow, WorkflowVersion
from app.modules.workflows.schemas import WorkflowDefinition

# Roles allowed to manage organization-wide approval operations.
MANAGEMENT_ROLES = {"OWNER", "ADMIN", "MANAGER"}


def validate_active_approver(
    db: Session,
    organization_id: uuid.UUID,
    user_id: uuid.UUID,
) -> None:
    """Ensure an assigned approver is an active organization member."""

    membership_id = db.scalar(
        select(Membership.id).where(
            Membership.organization_id == organization_id,
            Membership.user_id == user_id,
            Membership.status == "ACTIVE",
        )
    )

    if membership_id is None:
        raise ApplicationError(
            "workflow_invalid_definition",
            422,
        )


class WorkflowService:
    """Business operations for organization-scoped workflows."""

    def __init__(
        self,
        db: Session,
        organization_id: uuid.UUID,
        actor_id: uuid.UUID,
    ) -> None:
        self.db = db
        self.organization_id = organization_id
        self.actor_id = actor_id

    # --------------------------------------------------------------
    # Organization isolation
    # --------------------------------------------------------------

    def _get_workflow(
        self,
        workflow_id: uuid.UUID,
        *,
        lock: bool = False,
    ) -> Workflow:
        """Retrieve a workflow strictly inside the active organization."""

        statement = select(Workflow).where(
            Workflow.id == workflow_id,
            Workflow.organization_id == self.organization_id,
        )

        if lock:
            statement = statement.with_for_update()

        workflow = self.db.scalar(statement)

        if workflow is None:
            raise ApplicationError("resource_not_found", 404)

        return workflow

    def _commit(self) -> None:
        """Commit and translate expected database concurrency conflicts."""

        try:
            self.db.commit()

        except StaleDataError:
            self.db.rollback()
            raise ApplicationError(
                "workflow_version_conflict",
                409,
            ) from None

        except IntegrityError:
            self.db.rollback()
            raise ApplicationError(
                "resource_conflict",
                409,
            ) from None

    # --------------------------------------------------------------
    # Definition validation
    # --------------------------------------------------------------

    def _build_definition(self, raw: Any) -> dict[str, Any]:
        """Validate shape and approvers; return a JSON-safe definition."""

        try:
            definition = WorkflowDefinition.model_validate(raw)
        except ValidationError as exc:
            raise ApplicationError(
                "workflow_invalid_definition",
                422,
            ) from exc

        for approver_id in {s.approver_user_id for s in definition.steps}:
            validate_active_approver(
                self.db,
                self.organization_id,
                approver_id,
            )

        return definition.model_dump(mode="json")

    # --------------------------------------------------------------
    # Workflow creation
    # --------------------------------------------------------------

    def create_workflow(
        self,
        data: dict[str, Any],
    ) -> Workflow:
        """Create a new editable workflow draft."""

        workflow = Workflow(
            organization_id=self.organization_id,
            created_by_user_id=self.actor_id,
            name=data["name"],
            description=data.get("description"),
            definition=self._build_definition(data["definition"]),
            status="DRAFT",
            version=1,
        )

        self.db.add(workflow)
        # Generate the workflow identifier before creating its audit event.
        self.db.flush()
        self.db.refresh(workflow)
        self._audit(
            "WORKFLOW_CREATED",
            workflow.id,
            {"name": workflow.name},
        )
        self._commit()
        return workflow

    # --------------------------------------------------------------
    # Workflow retrieval
    # --------------------------------------------------------------

    def get_workflow(
        self,
        workflow_id: uuid.UUID,
    ) -> Workflow:
        """Retrieve one organization-owned workflow."""

        return self._get_workflow(workflow_id)

    def list_workflows(
        self,
        status: str | None = None,
    ) -> list[Workflow]:
        """List workflows belonging to the current organization."""

        statement = select(Workflow).where(
            Workflow.organization_id == self.organization_id,
        )

        if status is not None:
            statement = statement.where(
                Workflow.status == status,
            )

        statement = statement.order_by(
            Workflow.created_at.desc(),
            Workflow.id,
        )

        return list(self.db.scalars(statement).all())

    # --------------------------------------------------------------
    # Draft updates
    # --------------------------------------------------------------

    def update_workflow(
        self,
        workflow_id: uuid.UUID,
        data: dict[str, Any],
    ) -> Workflow:
        """Update a draft using optimistic concurrency control."""

        workflow = self._get_workflow(
            workflow_id,
            lock=True,
        )

        if workflow.status != "DRAFT":
            raise ApplicationError(
                "workflow_not_editable",
                409,
            )

        expected_version = data.pop("expected_version")

        if workflow.version != expected_version:
            raise ApplicationError(
                "workflow_version_conflict",
                409,
            )

        if "name" in data and data["name"] is None:
            raise ApplicationError(
                "workflow_invalid_definition",
                422,
            )

        if "definition" in data:
            if data["definition"] is None:
                raise ApplicationError(
                    "workflow_invalid_definition",
                    422,
                )
            data["definition"] = self._build_definition(
                data["definition"],
            )

        for field in ("name", "description", "definition"):
            if field in data:
                setattr(workflow, field, data[field])

        self._audit(
            "WORKFLOW_UPDATED",
            workflow.id,
            {
                "modified_fields": list(data.keys()),
                "version": workflow.version,
            },
        )
        self._commit()
        self.db.refresh(workflow)

        return workflow

    # --------------------------------------------------------------
    # Version publication
    # --------------------------------------------------------------

    def publish_workflow(
        self,
        workflow_id: uuid.UUID,
    ) -> WorkflowVersion:
        """Publish a new immutable snapshot of the current draft."""

        workflow = self._get_workflow(
            workflow_id,
            lock=True,
        )

        if workflow.status != "DRAFT":
            raise ApplicationError(
                "workflow_not_editable",
                409,
            )

        # Validate again at publication time. A draft must never be
        # published with invalid or unauthorized approvers.
        # This must run AFTER `workflow` has been loaded.
        snapshot = self._build_definition(workflow.definition)

        latest_version = self.db.scalar(
            select(func.max(WorkflowVersion.version_number)).where(
                WorkflowVersion.organization_id == self.organization_id,
                WorkflowVersion.workflow_id == workflow.id,
            )
        )

        next_version = (latest_version or 0) + 1

        published_version = WorkflowVersion(
            organization_id=self.organization_id,
            workflow_id=workflow.id,
            version_number=next_version,
            definition_snapshot={
                "name": workflow.name,
                "description": workflow.description,
                **snapshot,  # incluye "steps" en la raíz
            },
            published_by_user_id=self.actor_id,
        )

        self.db.add(published_version)
        # Populate published_version.id for the audit event.
        self.db.flush()

        workflow.status = "PUBLISHED"

        self._audit(
            "WORKFLOW_VERSION_PUBLISHED",
            workflow.id,
            {
                "workflow_version_id": str(published_version.id),
                "version_number": next_version,
            },
        )
        self._commit()
        self.db.refresh(published_version)

        return published_version

    # --------------------------------------------------------------
    # Version history
    # --------------------------------------------------------------

    def list_versions(
        self,
        workflow_id: uuid.UUID,
    ) -> list[WorkflowVersion]:
        """List immutable publications of an organization-owned workflow."""

        self._get_workflow(workflow_id)

        statement = (
            select(WorkflowVersion)
            .where(
                WorkflowVersion.organization_id == self.organization_id,
                WorkflowVersion.workflow_id == workflow_id,
            )
            .order_by(WorkflowVersion.version_number.desc())
        )

        return list(self.db.scalars(statement).all())

    def get_version(
        self,
        version_id: uuid.UUID,
    ) -> WorkflowVersion:
        """Retrieve an immutable workflow version."""

        version = self.db.scalar(
            select(WorkflowVersion).where(
                WorkflowVersion.id == version_id,
                WorkflowVersion.organization_id == self.organization_id,
            )
        )

        if version is None:
            raise ApplicationError(
                "resource_not_found",
                404,
            )

        return version

    # --------------------------------------------------------------
    # Archiving
    # --------------------------------------------------------------

    def archive_workflow(
        self,
        workflow_id: uuid.UUID,
    ) -> Workflow:
        """Archive a workflow without deleting its published versions."""

        workflow = self._get_workflow(
            workflow_id,
            lock=True,
        )

        if workflow.status == "ARCHIVED":
            raise ApplicationError(
                "resource_conflict",
                409,
            )

        workflow.status = "ARCHIVED"

        self._audit(
            "WORKFLOW_ARCHIVED",
            workflow.id,
        )
        self._commit()
        self.db.refresh(workflow)

        return workflow

    # --------------------------------------------------------------
    # Revisions
    # --------------------------------------------------------------

    def start_revision(
        self,
        workflow_id: uuid.UUID,
    ) -> Workflow:
        """Open a new editable draft while preserving published versions."""

        workflow = self._get_workflow(
            workflow_id,
            lock=True,
        )

        if workflow.status != "PUBLISHED":
            raise ApplicationError(
                "workflow_not_editable",
                409,
            )

        # Only the editable definition changes its lifecycle state.
        # Previously published snapshots remain untouched.
        workflow.status = "DRAFT"

        self._audit(
            "WORKFLOW_REVISION_STARTED",
            workflow.id,
        )
        self._commit()
        self.db.refresh(workflow)

        return workflow

    # --------------------------------------------------------------
    # Audit
    # --------------------------------------------------------------

    def _audit(
        self,
        action: str,
        resource_id: uuid.UUID,
        metadata: dict[str, Any] | None = None,
    ) -> None:
        """Append a workflow event to the current transaction."""

        AuditService(
            self.db,
            self.organization_id,
        ).record(
            actor_user_id=self.actor_id,
            action=action,
            resource_type="workflow",
            resource_id=resource_id,
            outcome="SUCCESS",
            metadata=metadata,
        )
