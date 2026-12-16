"""Application services for task management.

This module owns:
- Organization isolation.
- Membership and role validation.
- Task ownership and assignment rules.
- Status transitions.
- Optimistic concurrency.
- Comments and immutable history records.
"""

import json
import math
import uuid
from datetime import UTC, date, datetime, time
from typing import Any

from sqlalchemy import func, or_, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session
from sqlalchemy.orm.exc import StaleDataError

from app.core.exceptions import ApplicationError
from app.modules.audit.service import AuditService
from app.modules.authorization.models import Permission, Role, RolePermission
from app.modules.crm.models import Customer, Deal
from app.modules.notifications.service import NotificationService
from app.modules.organizations.models import Membership
from app.modules.tasks.models import Task, TaskComment, TaskHistory

MANAGEMENT_ROLES = {"OWNER", "ADMIN", "MANAGER"}

TERMINAL_STATUSES = {"COMPLETED", "CANCELLED"}

ALLOWED_TRANSITIONS: dict[str, set[str]] = {
    "TODO": {"IN_PROGRESS", "BLOCKED", "CANCELLED"},
    "IN_PROGRESS": {"TODO", "BLOCKED", "COMPLETED", "CANCELLED"},
    "BLOCKED": {"TODO", "IN_PROGRESS", "CANCELLED"},
    "COMPLETED": {"TODO"},
    "CANCELLED": set(),
}


def utc_now() -> datetime:
    """Return the current timezone-aware UTC timestamp."""
    return datetime.now(UTC)


def pagination_metadata(
    page: int,
    page_size: int,
    total: int,
) -> dict[str, int]:
    """Build the standard pagination response."""
    return {
        "page": page,
        "page_size": page_size,
        "total": total,
        "total_pages": math.ceil(total / page_size) if total else 0,
    }


class TaskService:
    """Business use cases for organization-scoped tasks."""

    def __init__(
        self,
        db: Session,
        organization_id: uuid.UUID,
        actor_id: uuid.UUID,
    ) -> None:
        self.db = db
        self.organization_id = organization_id
        self.actor_id = actor_id

        # Resolve the actor's current role from the active organization.
        self.actor_role = self._get_actor_role()

    # ------------------------------------------------------------------
    # Authorization helpers
    # ------------------------------------------------------------------

    def _get_actor_role(self) -> str:
        """Return the current actor's role in this organization."""

        result = self.db.execute(
            select(Role.code)
            .join(Membership, Membership.role_id == Role.id)
            .where(
                Membership.organization_id == self.organization_id,
                Membership.user_id == self.actor_id,
                Membership.status == "ACTIVE",
            )
        ).scalar_one_or_none()

        if result is None:
            raise ApplicationError("permission_denied", 403)

        return result

    def _is_manager(self) -> bool:
        """Check whether the actor has an organizational management role."""
        return self.actor_role in MANAGEMENT_ROLES

    def _require_role_permission(self, permission_code: str) -> None:
        """Verify an additional permission assigned to the actor's role."""

        allowed = self.db.scalar(
            select(Permission.id)
            .join(
                RolePermission,
                RolePermission.permission_id == Permission.id,
            )
            .join(
                Membership,
                Membership.role_id == RolePermission.role_id,
            )
            .where(
                Membership.organization_id == self.organization_id,
                Membership.user_id == self.actor_id,
                Membership.status == "ACTIVE",
                Permission.code == permission_code,
            )
            .limit(1)
        )

        if allowed is None:
            raise ApplicationError("permission_denied", 403)

    def _not_found(self) -> ApplicationError:
        """Conceal resources belonging to other organizations."""
        return ApplicationError("resource_not_found", 404)

    def _ensure_active_member(self, user_id: uuid.UUID) -> None:
        """Verify that an assignee has an active membership."""

        membership_id = self.db.scalar(
            select(Membership.id).where(
                Membership.organization_id == self.organization_id,
                Membership.user_id == user_id,
                Membership.status == "ACTIVE",
            )
        )

        if membership_id is None:
            raise ApplicationError("validation_error", 422)

    def _ensure_customer(self, customer_id: uuid.UUID | None) -> None:
        """Validate an optional CRM customer relationship."""

        if customer_id is None:
            return

        customer = self.db.scalar(
            select(Customer.id).where(
                Customer.id == customer_id,
                Customer.organization_id == self.organization_id,
                Customer.archived_at.is_(None),
            )
        )

        if customer is None:
            raise ApplicationError("validation_error", 422)

    def _ensure_deal(
        self,
        deal_id: uuid.UUID | None,
        customer_id: uuid.UUID | None,
    ) -> None:
        """Validate an optional opportunity and its customer association."""

        if deal_id is None:
            return

        deal = self.db.scalar(
            select(Deal).where(
                Deal.id == deal_id,
                Deal.organization_id == self.organization_id,
            )
        )

        if deal is None:
            raise ApplicationError("validation_error", 422)

        # If both CRM relationships are supplied, they must be consistent.
        if customer_id is not None and deal.customer_id != customer_id:
            raise ApplicationError("validation_error", 422)

    def _get_task(self, task_id: uuid.UUID) -> Task:
        """Retrieve a task strictly within the current tenant."""

        task = self.db.scalar(
            select(Task).where(
                Task.id == task_id,
                Task.organization_id == self.organization_id,
            )
        )

        if task is None:
            raise self._not_found()

        return task

    def _ensure_task_access(self, task: Task) -> None:
        """Verify that a non-manager can access their own task."""

        if self._is_manager():
            return

        if task.assigned_to_user_id != self.actor_id and task.created_by_user_id != self.actor_id:
            raise ApplicationError("permission_denied", 403)

    # ------------------------------------------------------------------
    # History and transaction helpers
    # ------------------------------------------------------------------

    def _add_history(
        self,
        task: Task,
        action: str,
        changes: dict[str, Any] | None = None,
    ) -> None:
        """Append an immutable record of a relevant business operation."""

        self.db.add(
            TaskHistory(
                organization_id=self.organization_id,
                task_id=task.id,
                actor_user_id=self.actor_id,
                action=action,
                changes=(
                    json.dumps(changes, default=str, sort_keys=True)
                    if changes is not None
                    else None
                ),
            )
        )

    def _add_audit(
        self,
        action: str,
        resource_id: uuid.UUID,
        metadata: dict[str, Any] | None = None,
    ) -> None:
        """Append a task-related event to the current transaction."""

        AuditService(
            self.db,
            self.organization_id,
        ).record(
            actor_user_id=self.actor_id,
            action=action,
            resource_type="task",
            resource_id=resource_id,
            outcome="SUCCESS",
            metadata=metadata,
        )

    def _commit(self) -> None:
        """Commit atomically and translate concurrency/database conflicts."""

        try:
            self.db.commit()

        except StaleDataError:
            self.db.rollback()
            raise ApplicationError("task_version_conflict", 409) from None

        except IntegrityError:
            self.db.rollback()
            raise ApplicationError("resource_conflict", 409) from None

    def _refresh[T](self, record: T) -> T:
        """Reload a persisted record after committing."""
        self.db.refresh(record)
        return record

    # ------------------------------------------------------------------
    # Task creation and retrieval
    # ------------------------------------------------------------------

    def create_task(self, data: dict[str, Any]) -> Task:
        """Create a task with server-controlled creator and initial status."""

        assignee_id = data.get("assigned_to_user_id") or self.actor_id

        # Members cannot create tasks assigned to arbitrary colleagues.
        if not self._is_manager() and assignee_id != self.actor_id:
            raise ApplicationError("permission_denied", 403)

        self._ensure_active_member(assignee_id)

        customer_id = data.get("customer_id")
        deal_id = data.get("deal_id")

        self._ensure_customer(customer_id)
        self._ensure_deal(deal_id, customer_id)

        task_data = dict(data)

        # Never accept server-controlled fields from the HTTP payload.
        task_data.pop("assigned_to_user_id", None)
        task_data.pop("status", None)
        task_data.pop("organization_id", None)
        task_data.pop("created_by_user_id", None)
        task_data.pop("version", None)

        task = Task(
            organization_id=self.organization_id,
            created_by_user_id=self.actor_id,
            assigned_to_user_id=assignee_id,
            status="TODO",
            version=1,
            **task_data,
        )

        self.db.add(task)
        self.db.flush()

        self._add_history(
            task,
            "CREATED",
            {
                "status": "TODO",
                "assigned_to_user_id": str(assignee_id),
                "priority": task.priority,
            },
        )
        self._add_audit(
            "TASK_CREATED",
            task.id,
            {
                "priority": task.priority,
                "assigned_to_user_id": str(assignee_id),
            },
        )

        # Avoid notifying users about their own task assignment.
        if assignee_id != self.actor_id:
            NotificationService(self.db).queue_template_email(
                user_id=assignee_id,
                organization_id=self.organization_id,
                purpose="task_assigned",
                template_name="task_assigned",
                subject="New task assigned",
                idempotency_key=f"task-assigned:{task.id}:1",
                context={
                    "recipient_name": "",
                    "task_title": task.title,
                    "due_date": (task.due_at.isoformat() if task.due_at else "Not specified"),
                    "application_url": "http://localhost:5173",
                },
            )
        self._commit()
        return self._refresh(task)

    def get_task(self, task_id: uuid.UUID) -> Task:
        """Retrieve an authorized task."""
        task = self._get_task(task_id)
        self._ensure_task_access(task)
        return task

    # ------------------------------------------------------------------
    # Task updates
    # ------------------------------------------------------------------

    def update_task(
        self,
        task_id: uuid.UUID,
        data: dict[str, Any],
    ) -> Task:
        """Update allowed task fields using optimistic concurrency."""

        task = self._get_task(task_id)
        self._ensure_task_access(task)

        if task.status in TERMINAL_STATUSES:
            raise ApplicationError("task_invalid_transition", 409)

        expected_version = data.pop("expected_version")

        if task.version != expected_version:
            raise ApplicationError("task_version_conflict", 409)

        # A member may edit descriptive fields on a task they own or created.
        # Sensitive operational fields remain manager-controlled.
        sensitive_fields = {
            "priority",
            "due_at",
            "customer_id",
            "deal_id",
        }

        if not self._is_manager() and sensitive_fields.intersection(data):
            raise ApplicationError("permission_denied", 403)

        if "customer_id" in data:
            self._ensure_customer(data["customer_id"])

        customer_id = data.get("customer_id", task.customer_id)
        deal_id = data.get("deal_id", task.deal_id)

        if "deal_id" in data or "customer_id" in data:
            self._ensure_deal(deal_id, customer_id)

        changes: dict[str, Any] = {}

        for field, new_value in data.items():
            old_value = getattr(task, field)

            if old_value != new_value:
                changes[field] = {
                    "old": old_value,
                    "new": new_value,
                }
                setattr(task, field, new_value)

        if not changes:
            raise ApplicationError("validation_error", 422)

        task.updated_at = utc_now()

        self._add_history(task, "UPDATED", changes)
        self._add_audit(
            "TASK_UPDATED",
            task.id,
            {
                "modified_fields": list(changes.keys()),
            },
        )
        self._commit()
        return self._refresh(task)

    # ------------------------------------------------------------------
    # Assignment and reassignment
    # ------------------------------------------------------------------

    def reassign_task(
        self,
        task_id: uuid.UUID,
        new_assignee_id: uuid.UUID,
        expected_version: int,
    ) -> Task:
        """Assign a task to another active member."""

        task = self._get_task(task_id)

        if not self._is_manager():
            raise ApplicationError("permission_denied", 403)

        if task.status in TERMINAL_STATUSES:
            raise ApplicationError("task_invalid_transition", 409)

        if task.version != expected_version:
            raise ApplicationError("task_version_conflict", 409)

        self._ensure_active_member(new_assignee_id)

        old_assignee = task.assigned_to_user_id

        if old_assignee == new_assignee_id:
            raise ApplicationError("validation_error", 422)

        task.assigned_to_user_id = new_assignee_id
        task.updated_at = utc_now()

        self._add_history(
            task,
            "ASSIGNED",
            {
                "old_assignee_user_id": str(old_assignee),
                "new_assignee_user_id": str(new_assignee_id),
            },
        )
        self._add_audit(
            "TASK_REASSIGNED",
            task.id,
            {
                "old_assignee_user_id": str(old_assignee),
                "new_assignee_user_id": str(new_assignee_id),
            },
        )
        # Notify the new assignee only after a valid reassignment.
        NotificationService(self.db).queue_template_email(
            user_id=new_assignee_id,
            organization_id=self.organization_id,
            purpose="task_assigned",
            template_name="task_assigned",
            subject="New task assigned",
            idempotency_key=(f"task-reassigned:{task.id}:{task.version + 1}"),
            context={
                "recipient_name": "",
                "task_title": task.title,
                "due_date": (task.due_at.isoformat() if task.due_at else "Not specified"),
                "application_url": "http://localhost:5173",
            },
        )
        self._commit()
        return self._refresh(task)

    # ------------------------------------------------------------------
    # Task status transitions
    # ------------------------------------------------------------------

    def transition_task(
        self,
        task_id: uuid.UUID,
        new_status: str,
        expected_version: int,
        completion_note: str | None = None,
    ) -> Task:
        """Execute an authorized and valid state transition."""

        task = self._get_task(task_id)
        self._ensure_task_access(task)

        if task.version != expected_version:
            raise ApplicationError("task_version_conflict", 409)

        current_status = task.status

        if new_status == current_status:
            raise ApplicationError("task_invalid_transition", 409)

        allowed = ALLOWED_TRANSITIONS.get(current_status, set())

        if new_status not in allowed:
            raise ApplicationError("task_invalid_transition", 409)

        # Reopening is a management operation, not a member operation.
        if current_status == "COMPLETED" and not self._is_manager():
            raise ApplicationError("permission_denied", 403)

        if new_status == "COMPLETED":
            # Completion is a separately authorized business operation.
            self._require_role_permission("task:complete")
            if not completion_note or len(completion_note.strip()) < 3:
                raise ApplicationError("task_completion_requirements", 422)

            task.completion_note = completion_note.strip()
            task.completed_at = utc_now()

            # Reopening a completed task requires an explicit RBAC permission.
        if current_status == "COMPLETED" and new_status == "TODO":
            self._require_role_permission("task:reopen")

        # Cancellation is a management operation.
        if new_status == "CANCELLED":
            self._require_role_permission("task:delete")

        elif new_status == "TODO" and current_status == "COMPLETED":
            # A reopened task must satisfy the completion requirements again.
            task.completion_note = None
            task.completed_at = None

        task.status = new_status
        task.updated_at = utc_now()

        action = (
            "REOPENED"
            if current_status == "COMPLETED" and new_status == "TODO"
            else "STATUS_CHANGED"
        )

        self._add_history(
            task,
            action,
            {
                "old_status": current_status,
                "new_status": new_status,
                "completion_note": (task.completion_note if new_status == "COMPLETED" else None),
            },
        )
        self._add_audit(
            "TASK_STATUS_CHANGED",
            task.id,
            {
                "old_status": current_status,
                "new_status": new_status,
            },
        )
        self._commit()
        return self._refresh(task)

    # ------------------------------------------------------------------
    # Operational task queries
    # ------------------------------------------------------------------

    def list_tasks(
        self,
        *,
        page: int,
        page_size: int,
        view: str = "mine",
        priority: str | None = None,
        status: str | None = None,
        assigned_to_user_id: uuid.UUID | None = None,
        due_from: date | None = None,
        due_to: date | None = None,
        overdue: bool | None = None,
    ) -> dict[str, Any]:
        """Return authorized, organization-scoped operational tasks."""

        statement = select(Task).where(
            Task.organization_id == self.organization_id,
        )

        if view == "mine":
            statement = statement.where(
                or_(
                    Task.assigned_to_user_id == self.actor_id,
                    Task.created_by_user_id == self.actor_id,
                )
            )

        elif view == "team":
            if not self._is_manager():
                raise ApplicationError("permission_denied", 403)

        else:
            raise ApplicationError("validation_error", 422)

        if priority:
            statement = statement.where(Task.priority == priority)

        if status:
            statement = statement.where(Task.status == status)

        if assigned_to_user_id:
            if not self._is_manager() and assigned_to_user_id != self.actor_id:
                raise ApplicationError("permission_denied", 403)

            statement = statement.where(Task.assigned_to_user_id == assigned_to_user_id)

        if due_from:
            statement = statement.where(
                Task.due_at
                >= datetime.combine(
                    due_from,
                    time.min,
                    tzinfo=UTC,
                )
            )

        if due_to:
            statement = statement.where(
                Task.due_at
                < datetime.combine(
                    date.fromordinal(due_to.toordinal() + 1),
                    time.min,
                    tzinfo=UTC,
                )
            )

        if overdue is True:
            statement = statement.where(
                Task.due_at < utc_now(),
                Task.status.notin_(TERMINAL_STATUSES),
            )

        elif overdue is False:
            statement = statement.where(
                or_(
                    Task.due_at.is_(None),
                    Task.due_at >= utc_now(),
                    Task.status.in_(TERMINAL_STATUSES),
                )
            )

        # Use a fixed ordering; never accept arbitrary SQL from clients.
        statement = statement.order_by(
            Task.due_at.asc().nullslast(),
            Task.created_at.desc(),
        )

        count_statement = select(func.count()).select_from(statement.order_by(None).subquery())

        total = self.db.scalar(count_statement) or 0

        items = self.db.scalars(statement.offset((page - 1) * page_size).limit(page_size)).all()

        return {
            "items": list(items),
            "pagination": pagination_metadata(page, page_size, total),
        }

    # ------------------------------------------------------------------
    # Comments
    # ------------------------------------------------------------------

    def create_comment(
        self,
        task_id: uuid.UUID,
        body: str,
    ) -> TaskComment:
        """Create a comment using the authenticated actor as author."""

        task = self._get_task(task_id)
        self._ensure_task_access(task)

        comment = TaskComment(
            organization_id=self.organization_id,
            task_id=task.id,
            author_user_id=self.actor_id,
            body=body,
        )

        self.db.add(comment)
        self.db.flush()

        self._add_history(
            task,
            "COMMENT_ADDED",
            {"comment_id": str(comment.id)},
        )
        self._add_audit(
            "TASK_COMMENT_CREATED",
            task.id,
            {
                "comment_id": str(comment.id),
            },
        )
        self._commit()
        return self._refresh(comment)

    def list_comments(
        self,
        task_id: uuid.UUID,
    ) -> list[TaskComment]:
        """List non-deleted comments for an authorized task."""

        task = self._get_task(task_id)
        self._ensure_task_access(task)

        return list(
            self.db.scalars(
                select(TaskComment)
                .where(
                    TaskComment.organization_id == self.organization_id,
                    TaskComment.task_id == task.id,
                    TaskComment.deleted_at.is_(None),
                )
                .order_by(TaskComment.created_at.asc())
            ).all()
        )

    def update_comment(
        self,
        comment_id: uuid.UUID,
        body: str,
    ) -> TaskComment:
        """Only the author may update their comment."""

        comment = self._get_comment(comment_id)

        if comment.author_user_id != self.actor_id:
            raise ApplicationError("permission_denied", 403)

        task = self._get_task(comment.task_id)

        old_body = comment.body
        comment.body = body
        comment.updated_at = utc_now()

        self._add_history(
            task,
            "COMMENT_UPDATED",
            {
                "comment_id": str(comment.id),
                "old_body": old_body,
                "new_body": body,
            },
        )
        self._add_audit(
            "TASK_COMMENT_UPDATE",
            task.id,
            {
                "comment_id": str(comment.id),
            },
        )
        self._commit()
        return self._refresh(comment)

    def delete_comment(self, comment_id: uuid.UUID) -> None:
        """Logically delete an authored comment."""

        comment = self._get_comment(comment_id)

        if comment.author_user_id != self.actor_id:
            raise ApplicationError("permission_denied", 403)

        task = self._get_task(comment.task_id)

        comment.deleted_at = utc_now()

        self._add_history(
            task,
            "COMMENT_DELETED",
            {"comment_id": str(comment.id)},
        )
        self._add_audit(
            "TASK_COMMENT_DELETE",
            task.id,
            {
                "comment_id": str(comment.id),
            },
        )
        self._commit()

    def _get_comment(self, comment_id: uuid.UUID) -> TaskComment:
        """Retrieve a non-deleted comment within the active organization."""

        comment = self.db.scalar(
            select(TaskComment).where(
                TaskComment.id == comment_id,
                TaskComment.organization_id == self.organization_id,
                TaskComment.deleted_at.is_(None),
            )
        )

        if comment is None:
            raise self._not_found()

        # The associated task is checked as an additional resource boundary.
        task = self._get_task(comment.task_id)
        self._ensure_task_access(task)

        return comment

    # ------------------------------------------------------------------
    # Change history
    # ------------------------------------------------------------------

    def list_history(
        self,
        task_id: uuid.UUID,
    ) -> list[TaskHistory]:
        """Return chronological change history for an authorized task."""

        task = self._get_task(task_id)
        self._ensure_task_access(task)

        return list(
            self.db.scalars(
                select(TaskHistory)
                .where(
                    TaskHistory.organization_id == self.organization_id,
                    TaskHistory.task_id == task.id,
                )
                .order_by(TaskHistory.created_at.asc())
            ).all()
        )
