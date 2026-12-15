"""REST endpoints for approval requests and decisions."""

import uuid
from typing import Annotated, Literal

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.modules.authorization.dependencies import require_permission
from app.modules.identity.dependencies import CurrentUser
from app.modules.organizations.dependencies import OrganizationContext
from app.modules.workflows.approval_service import ApprovalService
from app.modules.workflows.schemas import (
    ApprovalCancellationInput,
    ApprovalCreate,
    ApprovalDecisionInput,
    ApprovalDecisionResponse,
    ApprovalDetailResponse,
    ApprovalResponse,
    ApprovalStepResponse,
)

router = APIRouter(tags=["Approvals"])


def _service(
    db: Session,
    context: OrganizationContext,
    user_id: uuid.UUID,
) -> ApprovalService:
    """Build the approval service from validated tenant context."""

    return ApprovalService(
        db=db,
        organization_id=context.organization.id,
        actor_id=user_id,
    )


def _detail_response(
    service: ApprovalService,
    request_id: uuid.UUID,
) -> ApprovalDetailResponse:
    """Build a request response including steps and decision history."""

    request = service.get_request(request_id)

    steps = service.get_steps(request_id)
    decisions = service.get_decisions(request_id)

    base = ApprovalResponse.model_validate(request)

    return ApprovalDetailResponse(
        **base.model_dump(exclude={"steps"}),
        steps=[ApprovalStepResponse.model_validate(item) for item in steps],
        decisions=[ApprovalDecisionResponse.model_validate(item) for item in decisions],
    )


@router.post(
    "/approvals",
    response_model=ApprovalDetailResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_approval(
    data: ApprovalCreate,
    user: CurrentUser,
    context: OrganizationContext = Depends(require_permission("approval:create")),
    db: Session = Depends(get_db),
) -> ApprovalDetailResponse:
    """Create a request from an immutable published workflow version."""

    service = _service(db, context, user.id)

    request = service.create_request(data.model_dump(mode="python"))

    return _detail_response(service, request.id)


@router.get(
    "/approvals",
    response_model=list[ApprovalResponse],
)
def list_approvals(
    user: CurrentUser,
    context: OrganizationContext = Depends(require_permission("approval:read")),
    db: Session = Depends(get_db),
    approval_status: Annotated[
        Literal["PENDING", "APPROVED", "REJECTED", "CANCELLED"] | None,
        Query(alias="status"),
    ] = None,
) -> list[ApprovalResponse]:
    """List approval requests visible to the authenticated actor."""

    records = _service(
        db,
        context,
        user.id,
    ).list_requests(approval_status)

    return [ApprovalResponse.model_validate(item) for item in records]


@router.get(
    "/approvals/{request_id}",
    response_model=ApprovalDetailResponse,
)
def get_approval(
    request_id: uuid.UUID,
    user: CurrentUser,
    context: OrganizationContext = Depends(require_permission("approval:read")),
    db: Session = Depends(get_db),
) -> ApprovalDetailResponse:
    """Retrieve a request, its steps, and its decision history."""

    return _detail_response(
        _service(db, context, user.id),
        request_id,
    )


@router.post(
    "/approvals/{request_id}/decision",
    response_model=ApprovalDetailResponse,
)
def decide_approval(
    request_id: uuid.UUID,
    data: ApprovalDecisionInput,
    user: CurrentUser,
    context: OrganizationContext = Depends(require_permission("approval:decide")),
    db: Session = Depends(get_db),
) -> ApprovalDetailResponse:
    """Approve or reject the currently active approval step."""

    service = _service(db, context, user.id)

    request = service.decide(
        request_id,
        decision=data.decision,
        comment=data.comment,
        expected_version=data.expected_version,
    )

    return _detail_response(
        service,
        request.id,
    )


@router.post(
    "/approvals/{request_id}/cancel",
    response_model=ApprovalDetailResponse,
)
def cancel_approval(
    request_id: uuid.UUID,
    data: ApprovalCancellationInput,
    user: CurrentUser,
    context: OrganizationContext = Depends(require_permission("approval:cancel")),
    db: Session = Depends(get_db),
) -> ApprovalDetailResponse:
    """Cancel an authorized pending approval request."""

    service = _service(db, context, user.id)

    request = service.cancel_request(
        request_id,
        reason=data.reason,
        expected_version=data.expected_version,
    )

    return _detail_response(
        service,
        request.id,
    )
