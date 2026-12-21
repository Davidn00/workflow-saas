"""Organization-scoped knowledge source extraction."""

import uuid
from dataclasses import dataclass

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.modules.crm.models import Customer, CustomerNote, Deal
from app.modules.tasks.models import Task, TaskComment


@dataclass(frozen=True)
class KnowledgeSource:
    """Sanitized representation of an indexable business resource."""

    source_type: str
    source_id: uuid.UUID
    title: str
    content: str
    source_version: int


class KnowledgeSourceRegistry:
    """Extract supported domain resources without exposing ORM objects."""

    def __init__(
        self,
        db: Session,
        organization_id: uuid.UUID,
    ) -> None:
        self.db = db
        self.organization_id = organization_id

    def load(
        self,
        *,
        source_type: str,
        source_id: uuid.UUID,
    ) -> KnowledgeSource | None:
        """Load a single resource under an explicit tenant filter."""

        # Each branch uses its own variable name. Reusing one name (for
        # example "item") makes mypy fix its type to the first branch
        # (Customer | None) and reject the attributes of the other models.

        if source_type == "CUSTOMER":
            customer = self.db.scalar(
                select(Customer).where(
                    Customer.id == source_id,
                    Customer.organization_id == self.organization_id,
                    Customer.archived_at.is_(None),
                )
            )

            if customer is None:
                return None

            content = "\n".join(
                filter(
                    None,
                    [
                        f"Customer: {customer.name}",
                        f"Industry: {customer.industry}",
                        f"Description: {customer.description}",
                        f"Website: {customer.website}",
                        f"Status: {customer.status}",
                    ],
                )
            )

            return KnowledgeSource(
                source_type="CUSTOMER",
                source_id=customer.id,
                title=customer.name,
                content=content,
                source_version=int(customer.updated_at.timestamp() * 1_000_000),
            )

        if source_type == "NOTE":
            note = self.db.scalar(
                select(CustomerNote).where(
                    CustomerNote.id == source_id,
                    CustomerNote.organization_id == self.organization_id,
                    CustomerNote.deleted_at.is_(None),
                )
            )

            if note is None:
                return None

            return KnowledgeSource(
                source_type="NOTE",
                source_id=note.id,
                title="Customer internal note",
                content=note.body,
                source_version=int(note.updated_at.timestamp() * 1_000_000),
            )

        if source_type == "DEAL":
            deal = self.db.scalar(
                select(Deal).where(
                    Deal.id == source_id,
                    Deal.organization_id == self.organization_id,
                )
            )

            if deal is None:
                return None

            content = "\n".join(
                filter(
                    None,
                    [
                        f"Opportunity: {deal.title}",
                        f"Description: {deal.description}",
                        f"Stage: {deal.stage}",
                        f"Amount: {deal.amount} {deal.currency}",
                        f"Expected close: {deal.expected_close_date}",
                    ],
                )
            )

            return KnowledgeSource(
                source_type="DEAL",
                source_id=deal.id,
                title=deal.title,
                content=content,
                source_version=int(deal.updated_at.timestamp() * 1_000_000),
            )

        if source_type == "TASK":
            task = self.db.scalar(
                select(Task).where(
                    Task.id == source_id,
                    Task.organization_id == self.organization_id,
                )
            )

            if task is None:
                return None

            content = "\n".join(
                filter(
                    None,
                    [
                        f"Task: {task.title}",
                        f"Description: {task.description}",
                        f"Priority: {task.priority}",
                        f"Status: {task.status}",
                        f"Due date: {task.due_at}",
                    ],
                )
            )

            return KnowledgeSource(
                source_type="TASK",
                source_id=task.id,
                title=task.title,
                content=content,
                source_version=int(task.updated_at.timestamp() * 1_000_000),
            )

        if source_type == "COMMENT":
            comment = self.db.scalar(
                select(TaskComment).where(
                    TaskComment.id == source_id,
                    TaskComment.organization_id == self.organization_id,
                    TaskComment.deleted_at.is_(None),
                )
            )

            if comment is None:
                return None

            return KnowledgeSource(
                source_type="COMMENT",
                source_id=comment.id,
                title="Task comment",
                content=comment.body,
                source_version=int(comment.updated_at.timestamp() * 1_000_000),
            )

        # File indexing is deliberately unavailable until a private
        # document-storage module is integrated.
        if source_type == "FILE":
            return None

        raise ValueError("Unsupported knowledge source type.")
