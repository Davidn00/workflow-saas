"""REST endpoints for the task management module."""

import json
import uuid
from datetime import date
from typing import Annotated, Literal

from fastapi import APIRouter, Depends, Query, Response, status
from sqlalchemy.orm import Session

from app.core.exceptions import ApplicationError
from app.db.session import get_db
from app.modules.authorization.dependencies import require_permission
from app.modules.identity.dependencies import CurrentUser
from app.modules.organizations.dependencies import OrganizationContext
from app.modules.tasks.models import TaskHistory
from app.modules.tasks.schemas import (
    Page,
    TaskCommentCreate,
    TaskCommentResponse,
    TaskCommentUpdate,
    TaskCreate,
    TaskHistoryResponse,
    TaskReassign,
    TaskResponse,
    TaskTransition,
    TaskUpdate,
)
from app.modules.tasks.service import TaskService

router = APIRouter(tags=["Task Management"])


def _service(
    db: Session,
    context: OrganizationContext,
    user_id: uuid.UUID,
) -> TaskService:
    """Construct the task service using validated tenant context."""

    return TaskService(
        db=db,
        organization_id=context.organization.id,
        actor_id=user_id,
    )


# def _history_response(record: object) -> TaskHistoryResponse:
def _history_response(item: TaskHistory) -> TaskHistoryResponse:
    """Deserialize stored JSON changes into the public response contract."""

    changes = item.changes

    return TaskHistoryResponse(
        id=item.id,
        organization_id=item.organization_id,
        task_id=item.task_id,
        actor_user_id=item.actor_user_id,
        action=item.action,
        changes=json.loads(changes) if changes else None,
        created_at=item.created_at,
    )


# ----------------------------------------------------------------------
# Task creation
# ----------------------------------------------------------------------


@router.post(
    "/tasks",
    response_model=TaskResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_task(
    data: TaskCreate,
    user: CurrentUser,
    context: OrganizationContext = Depends(require_permission("task:create")),
    db: Session = Depends(get_db),
) -> TaskResponse:
    """Create a task inside the active organization."""

    task = _service(db, context, user.id).create_task(data.model_dump())

    return TaskResponse.model_validate(task)


# ----------------------------------------------------------------------
# Operational views
# ----------------------------------------------------------------------


@router.get(
    "/tasks/mine",
    response_model=Page[TaskResponse],
)
def list_my_tasks(
    user: CurrentUser,
    context: OrganizationContext = Depends(require_permission("task:read")),
    db: Session = Depends(get_db),
    page: Annotated[int, Query(ge=1)] = 1,
    page_size: Annotated[int, Query(ge=1, le=100)] = 20,
    priority: Literal["LOW", "MEDIUM", "HIGH", "URGENT"] | None = None,
    task_status: Annotated[
        Literal["TODO", "IN_PROGRESS", "BLOCKED", "COMPLETED", "CANCELLED"] | None,
        Query(alias="status"),
    ] = None,
    assigned_to_user_id: uuid.UUID | None = None,
    due_from: date | None = None,
    due_to: date | None = None,
    overdue: bool | None = None,
) -> Page[TaskResponse]:
    """List tasks assigned to or created by the authenticated user."""

    if due_from and due_to and due_from > due_to:
        raise ApplicationError("validation_error", 422)

    result = _service(db, context, user.id).list_tasks(
        page=page,
        page_size=page_size,
        view="mine",
        priority=priority,
        status=task_status,
        assigned_to_user_id=assigned_to_user_id,
        due_from=due_from,
        due_to=due_to,
        overdue=overdue,
    )

    return Page[TaskResponse](
        items=[TaskResponse.model_validate(item) for item in result["items"]],
        pagination=result["pagination"],
    )


@router.get(
    "/tasks/team",
    response_model=Page[TaskResponse],
)
def list_team_tasks(
    user: CurrentUser,
    context: OrganizationContext = Depends(require_permission("task:read")),
    db: Session = Depends(get_db),
    page: Annotated[int, Query(ge=1)] = 1,
    page_size: Annotated[int, Query(ge=1, le=100)] = 20,
    priority: Literal["LOW", "MEDIUM", "HIGH", "URGENT"] | None = None,
    task_status: Annotated[
        Literal["TODO", "IN_PROGRESS", "BLOCKED", "COMPLETED", "CANCELLED"] | None,
        Query(alias="status"),
    ] = None,
    assigned_to_user_id: uuid.UUID | None = None,
    due_from: date | None = None,
    due_to: date | None = None,
    overdue: bool | None = None,
) -> Page[TaskResponse]:
    """List tasks across the organization for authorized managers."""

    if due_from and due_to and due_from > due_to:
        raise ApplicationError("validation_error", 422)

    result = _service(db, context, user.id).list_tasks(
        page=page,
        page_size=page_size,
        view="team",
        priority=priority,
        status=task_status,
        assigned_to_user_id=assigned_to_user_id,
        due_from=due_from,
        due_to=due_to,
        overdue=overdue,
    )

    return Page[TaskResponse](
        items=[TaskResponse.model_validate(item) for item in result["items"]],
        pagination=result["pagination"],
    )


# ----------------------------------------------------------------------
# Task retrieval and updates
# ----------------------------------------------------------------------


@router.get(
    "/tasks/{task_id}",
    response_model=TaskResponse,
)
def get_task(
    task_id: uuid.UUID,
    user: CurrentUser,
    context: OrganizationContext = Depends(require_permission("task:read")),
    db: Session = Depends(get_db),
) -> TaskResponse:
    """Retrieve an authorized task."""

    task = _service(db, context, user.id).get_task(task_id)

    return TaskResponse.model_validate(task)


@router.patch(
    "/tasks/{task_id}",
    response_model=TaskResponse,
)
def update_task(
    task_id: uuid.UUID,
    data: TaskUpdate,
    user: CurrentUser,
    context: OrganizationContext = Depends(require_permission("task:update")),
    db: Session = Depends(get_db),
) -> TaskResponse:
    """Update editable task fields with version verification."""

    task = _service(db, context, user.id).update_task(
        task_id,
        data.model_dump(
            exclude_unset=True,
        ),
    )

    return TaskResponse.model_validate(task)


# ----------------------------------------------------------------------
# Assignment
# ----------------------------------------------------------------------


@router.post(
    "/tasks/{task_id}/assign",
    response_model=TaskResponse,
)
def reassign_task(
    task_id: uuid.UUID,
    data: TaskReassign,
    user: CurrentUser,
    context: OrganizationContext = Depends(require_permission("task:assign")),
    db: Session = Depends(get_db),
) -> TaskResponse:
    """Assign a task to an active organization member."""

    task = _service(db, context, user.id).reassign_task(
        task_id=task_id,
        new_assignee_id=data.assigned_to_user_id,
        expected_version=data.expected_version,
    )

    return TaskResponse.model_validate(task)


# ----------------------------------------------------------------------
# Status transitions
# ----------------------------------------------------------------------


@router.post(
    "/tasks/{task_id}/transition",
    response_model=TaskResponse,
)
def transition_task(
    task_id: uuid.UUID,
    data: TaskTransition,
    user: CurrentUser,
    context: OrganizationContext = Depends(require_permission("task:update")),
    db: Session = Depends(get_db),
) -> TaskResponse:
    """Apply an authorized state transition."""

    # A dedicated permission is required for reopening.
    # The service additionally verifies that the current status is
    # COMPLETED and that the actor has a management role.

    task = _service(db, context, user.id).transition_task(
        task_id=task_id,
        new_status=data.status,
        expected_version=data.expected_version,
        completion_note=data.completion_note,
    )

    return TaskResponse.model_validate(task)


# ----------------------------------------------------------------------
# Comments
# ----------------------------------------------------------------------


@router.post(
    "/tasks/{task_id}/comments",
    response_model=TaskCommentResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_comment(
    task_id: uuid.UUID,
    data: TaskCommentCreate,
    user: CurrentUser,
    context: OrganizationContext = Depends(require_permission("task:comment:create")),
    db: Session = Depends(get_db),
) -> TaskCommentResponse:
    """Create a task comment."""

    comment = _service(db, context, user.id).create_comment(
        task_id,
        data.body,
    )

    return TaskCommentResponse.model_validate(comment)


@router.get(
    "/tasks/{task_id}/comments",
    response_model=list[TaskCommentResponse],
)
def list_comments(
    task_id: uuid.UUID,
    user: CurrentUser,
    context: OrganizationContext = Depends(require_permission("task:comment:read")),
    db: Session = Depends(get_db),
) -> list[TaskCommentResponse]:
    """List task comments."""

    records = _service(db, context, user.id).list_comments(task_id)

    return [TaskCommentResponse.model_validate(item) for item in records]


@router.patch(
    "/task-comments/{comment_id}",
    response_model=TaskCommentResponse,
)
def update_comment(
    comment_id: uuid.UUID,
    data: TaskCommentUpdate,
    user: CurrentUser,
    context: OrganizationContext = Depends(require_permission("task:comment:update")),
    db: Session = Depends(get_db),
) -> TaskCommentResponse:
    """Update an authored comment."""

    comment = _service(db, context, user.id).update_comment(
        comment_id,
        data.body,
    )

    return TaskCommentResponse.model_validate(comment)


@router.delete(
    "/task-comments/{comment_id}",
    status_code=status.HTTP_204_NO_CONTENT,
)
def delete_comment(
    comment_id: uuid.UUID,
    user: CurrentUser,
    context: OrganizationContext = Depends(require_permission("task:comment:delete")),
    db: Session = Depends(get_db),
) -> Response:
    """Logically delete an authored comment."""

    _service(db, context, user.id).delete_comment(comment_id)

    return Response(status_code=status.HTTP_204_NO_CONTENT)


# ----------------------------------------------------------------------
# Task history
# ----------------------------------------------------------------------


@router.get(
    "/tasks/{task_id}/history",
    response_model=list[TaskHistoryResponse],
)
def list_task_history(
    task_id: uuid.UUID,
    user: CurrentUser,
    context: OrganizationContext = Depends(require_permission("task:history:read")),
    db: Session = Depends(get_db),
) -> list[TaskHistoryResponse]:
    """Return the chronological task change history."""

    records = _service(db, context, user.id).list_history(task_id)

    return [_history_response(record) for record in records]
