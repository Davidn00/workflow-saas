"""REST endpoints for workflow definitions and publication."""

import uuid
from typing import Annotated, Literal

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.modules.authorization.dependencies import require_permission
from app.modules.identity.dependencies import CurrentUser
from app.modules.organizations.dependencies import OrganizationContext
from app.modules.workflows.schemas import (
    WorkflowCreate,
    WorkflowResponse,
    WorkflowUpdate,
    WorkflowVersionResponse,
)
from app.modules.workflows.service import WorkflowService

router = APIRouter(tags=["Workflows"])


def _service(
    db: Session,
    context: OrganizationContext,
    user_id: uuid.UUID,
) -> WorkflowService:
    """Build a workflow service using the validated tenant context."""

    return WorkflowService(
        db=db,
        organization_id=context.organization.id,
        actor_id=user_id,
    )


@router.post(
    "/workflows",
    response_model=WorkflowResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_workflow(
    data: WorkflowCreate,
    user: CurrentUser,
    context: OrganizationContext = Depends(require_permission("workflow:create")),
    db: Session = Depends(get_db),
) -> WorkflowResponse:
    """Create a new workflow draft."""

    workflow = _service(
        db,
        context,
        user.id,
    ).create_workflow(
        data.model_dump(mode="json"),
    )

    return WorkflowResponse.model_validate(workflow)


@router.get(
    "/workflows",
    response_model=list[WorkflowResponse],
)
def list_workflows(
    user: CurrentUser,
    context: OrganizationContext = Depends(require_permission("workflow:read")),
    db: Session = Depends(get_db),
    workflow_status: Annotated[
        Literal["DRAFT", "PUBLISHED", "ARCHIVED"] | None,
        Query(alias="status"),
    ] = None,
) -> list[WorkflowResponse]:
    """List workflows within the active organization."""

    records = _service(
        db,
        context,
        user.id,
    ).list_workflows(workflow_status)

    return [WorkflowResponse.model_validate(item) for item in records]


@router.get(
    "/workflows/{workflow_id}",
    response_model=WorkflowResponse,
)
def get_workflow(
    workflow_id: uuid.UUID,
    user: CurrentUser,
    context: OrganizationContext = Depends(require_permission("workflow:read")),
    db: Session = Depends(get_db),
) -> WorkflowResponse:
    """Retrieve an organization-owned workflow."""

    workflow = _service(
        db,
        context,
        user.id,
    ).get_workflow(workflow_id)

    return WorkflowResponse.model_validate(workflow)


@router.patch(
    "/workflows/{workflow_id}",
    response_model=WorkflowResponse,
)
def update_workflow(
    workflow_id: uuid.UUID,
    data: WorkflowUpdate,
    user: CurrentUser,
    context: OrganizationContext = Depends(require_permission("workflow:update")),
    db: Session = Depends(get_db),
) -> WorkflowResponse:
    """Update a draft using optimistic concurrency."""

    workflow = _service(
        db,
        context,
        user.id,
    ).update_workflow(
        workflow_id,
        data.model_dump(
            mode="json",
            exclude_unset=True,
        ),
    )

    return WorkflowResponse.model_validate(workflow)


@router.post(
    "/workflows/{workflow_id}/publish",
    response_model=WorkflowVersionResponse,
    status_code=status.HTTP_201_CREATED,
)
def publish_workflow(
    workflow_id: uuid.UUID,
    user: CurrentUser,
    context: OrganizationContext = Depends(require_permission("workflow:publish")),
    db: Session = Depends(get_db),
) -> WorkflowVersionResponse:
    """Publish an immutable version of a draft."""

    version = _service(
        db,
        context,
        user.id,
    ).publish_workflow(workflow_id)

    return WorkflowVersionResponse.model_validate(version)


@router.post(
    "/workflows/{workflow_id}/revisions",
    response_model=WorkflowResponse,
)
def start_workflow_revision(
    workflow_id: uuid.UUID,
    user: CurrentUser,
    context: OrganizationContext = Depends(require_permission("workflow:update")),
    db: Session = Depends(get_db),
) -> WorkflowResponse:
    """Open a new editable revision without changing published snapshots."""

    workflow = _service(
        db,
        context,
        user.id,
    ).start_revision(workflow_id)

    return WorkflowResponse.model_validate(workflow)


@router.get(
    "/workflows/{workflow_id}/versions",
    response_model=list[WorkflowVersionResponse],
)
def list_workflow_versions(
    workflow_id: uuid.UUID,
    user: CurrentUser,
    context: OrganizationContext = Depends(require_permission("workflow:read")),
    db: Session = Depends(get_db),
) -> list[WorkflowVersionResponse]:
    """List immutable published versions."""

    records = _service(
        db,
        context,
        user.id,
    ).list_versions(workflow_id)

    return [WorkflowVersionResponse.model_validate(item) for item in records]


@router.get(
    "/workflow-versions/{version_id}",
    response_model=WorkflowVersionResponse,
)
def get_workflow_version(
    version_id: uuid.UUID,
    user: CurrentUser,
    context: OrganizationContext = Depends(require_permission("workflow:read")),
    db: Session = Depends(get_db),
) -> WorkflowVersionResponse:
    """Retrieve a published workflow snapshot."""

    version = _service(
        db,
        context,
        user.id,
    ).get_version(version_id)

    return WorkflowVersionResponse.model_validate(version)


@router.post(
    "/workflows/{workflow_id}/archive",
    response_model=WorkflowResponse,
)
def archive_workflow(
    workflow_id: uuid.UUID,
    user: CurrentUser,
    context: OrganizationContext = Depends(require_permission("workflow:update")),
    db: Session = Depends(get_db),
) -> WorkflowResponse:
    """Archive a workflow without deleting its history."""

    workflow = _service(
        db,
        context,
        user.id,
    ).archive_workflow(workflow_id)

    return WorkflowResponse.model_validate(workflow)
