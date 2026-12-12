"""CRM application services.

Routers only translate HTTP contracts. This service owns business rules,
organization scoping, transactions, duplicate handling, and pipeline rules.
"""

import math
import unicodedata
import uuid
from datetime import UTC, date, datetime
from decimal import Decimal
from typing import Any

from sqlalchemy import func, or_, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.exceptions import ApplicationError
from app.modules.crm.models import Contact, Customer, CustomerNote, Deal
from app.modules.organizations.models import Membership

OPEN_STAGES = ("PROSPECTING", "QUALIFICATION", "PROPOSAL", "NEGOTIATION")
ALLOWED_TRANSITIONS: dict[str, set[str]] = {
    "PROSPECTING": {"QUALIFICATION", "LOST"},
    "QUALIFICATION": {"PROSPECTING", "PROPOSAL", "LOST"},
    "PROPOSAL": {"QUALIFICATION", "NEGOTIATION", "LOST"},
    "NEGOTIATION": {"PROPOSAL", "WON", "LOST"},
    "WON": set(),
    "LOST": set(),
}


def _duplicate_key(value: str) -> str:
    """Build a stable, case-insensitive key for customer-name uniqueness."""
    normalized = unicodedata.normalize("NFKC", " ".join(value.split()))
    return normalized.casefold()


def _pagination(page: int, page_size: int, total: int) -> dict[str, int]:
    """Build the standard pagination metadata."""
    return {
        "page": page,
        "page_size": page_size,
        "total": total,
        "total_pages": math.ceil(total / page_size) if total else 0,
    }


class CRMService:
    """Use-case implementation for the CRM domain."""

    def __init__(self, db: Session, organization_id: uuid.UUID, actor_id: uuid.UUID):
        self.db = db
        self.organization_id = organization_id
        self.actor_id = actor_id

    def _not_found(self) -> ApplicationError:
        # Deliberately conceal whether an identifier exists in another tenant.
        return ApplicationError("resource_not_found", 404)

    def _ensure_active_member(self, user_id: uuid.UUID) -> None:
        membership_id = self.db.scalar(
            select(Membership.id).where(
                Membership.organization_id == self.organization_id,
                Membership.user_id == user_id,
                Membership.status == "ACTIVE",
            )
        )
        if membership_id is None:
            raise ApplicationError("validation_error", 422)

    def _customer(self, customer_id: uuid.UUID) -> Customer:
        customer = self.db.scalar(
            select(Customer).where(
                Customer.id == customer_id,
                Customer.organization_id == self.organization_id,
                Customer.archived_at.is_(None),
            )
        )
        if customer is None:
            raise self._not_found()
        return customer

    def _contact(self, contact_id: uuid.UUID) -> Contact:
        contact = self.db.scalar(
            select(Contact).where(
                Contact.id == contact_id,
                Contact.organization_id == self.organization_id,
            )
        )
        if contact is None:
            raise self._not_found()
        return contact

    def _deal(self, deal_id: uuid.UUID) -> Deal:
        deal = self.db.scalar(
            select(Deal).where(
                Deal.id == deal_id,
                Deal.organization_id == self.organization_id,
            )
        )
        if deal is None:
            raise self._not_found()
        return deal

    def _commit(self) -> None:
        """Commit and translate database uniqueness/FK conflicts consistently."""
        try:
            self.db.commit()
        except IntegrityError:
            self.db.rollback()
            raise ApplicationError("resource_conflict", 409) from None

    # ------------------------------------------------------------------
    # Customers
    # ------------------------------------------------------------------
    def create_customer(self, data: dict[str, Any]) -> Customer:
        owner_id = data.get("owner_user_id")
        if owner_id is not None:
            self._ensure_active_member(owner_id)

        customer = Customer(
            organization_id=self.organization_id,
            created_by_user_id=self.actor_id,
            normalized_name=_duplicate_key(data["name"]),
            **data,
        )
        self.db.add(customer)
        self._commit()
        self.db.refresh(customer)
        return customer

    def get_customer(self, customer_id: uuid.UUID) -> Customer:
        return self._customer(customer_id)

    def list_customers(
        self,
        *,
        page: int,
        page_size: int,
        search: str | None = None,
        status: str | None = None,
        owner_user_id: uuid.UUID | None = None,
        created_from: date | None = None,
        created_to: date | None = None,
        sort_by: str = "created_at",
        sort_order: str = "desc",
    ) -> dict[str, Any]:
        # Never interpolate a client-supplied SQL identifier.
        sort_columns = {
            "name": Customer.name,
            "created_at": Customer.created_at,
            "updated_at": Customer.updated_at,
        }
        statement = select(Customer).where(
            Customer.organization_id == self.organization_id,
            Customer.archived_at.is_(None),
        )
        if search:
            pattern = f"%{search.strip()}%"
            statement = statement.where(
                or_(Customer.name.ilike(pattern), Customer.email.ilike(pattern))
            )
        if status:
            statement = statement.where(Customer.status == status)
        if owner_user_id:
            statement = statement.where(Customer.owner_user_id == owner_user_id)
        if created_from:
            statement = statement.where(func.date(Customer.created_at) >= created_from)
        if created_to:
            statement = statement.where(func.date(Customer.created_at) <= created_to)

        total = self.db.scalar(select(func.count()).select_from(statement.subquery())) or 0
        column = sort_columns[sort_by]
        statement = statement.order_by(
            column.asc() if sort_order == "asc" else column.desc(),
            Customer.id.asc(),
        )
        records = self.db.scalars(statement.offset((page - 1) * page_size).limit(page_size)).all()
        return {
            "items": records,
            "pagination": _pagination(page, page_size, total),
        }

    def update_customer(self, customer_id: uuid.UUID, changes: dict[str, Any]) -> Customer:
        customer = self._customer(customer_id)
        if "owner_user_id" in changes and changes["owner_user_id"] is not None:
            self._ensure_active_member(changes["owner_user_id"])

        for field in ("name", "customer_type", "status"):
            if field in changes and changes[field] is None:
                raise ApplicationError("validation_error", 422)

        if "name" in changes:
            customer.normalized_name = _duplicate_key(changes["name"])
        for field, value in changes.items():
            setattr(customer, field, value)

        customer.updated_at = datetime.now(UTC)
        self._commit()
        self.db.refresh(customer)
        return customer

    def archive_customer(self, customer_id: uuid.UUID) -> None:
        customer = self._customer(customer_id)
        customer.status = "INACTIVE"
        customer.archived_at = datetime.now(UTC)
        customer.updated_at = datetime.now(UTC)
        self._commit()

    # ------------------------------------------------------------------
    # Contacts
    # ------------------------------------------------------------------
    def create_contact(self, customer_id: uuid.UUID, data: dict[str, Any]) -> Contact:
        self._customer(customer_id)
        contact = Contact(
            organization_id=self.organization_id,
            customer_id=customer_id,
            created_by_user_id=self.actor_id,
            **data,
        )
        if contact.is_primary:
            self._clear_primary_contact(customer_id)
        self.db.add(contact)
        self._commit()
        self.db.refresh(contact)
        return contact

    def _clear_primary_contact(
        self, customer_id: uuid.UUID, except_id: uuid.UUID | None = None
    ) -> None:
        statement = select(Contact).where(
            Contact.organization_id == self.organization_id,
            Contact.customer_id == customer_id,
            Contact.is_primary.is_(True),
        )
        if except_id:
            statement = statement.where(Contact.id != except_id)
        for item in self.db.scalars(statement).all():
            item.is_primary = False
        # Autoflush is disabled by the project session factory. Flush these
        # changes before inserting/updating the new primary contact so that
        # the partial unique index is satisfied in the same transaction.
        self.db.flush()

    def list_contacts(self, customer_id: uuid.UUID) -> list[Contact]:
        self._customer(customer_id)
        return list(
            self.db.scalars(
                select(Contact)
                .where(
                    Contact.organization_id == self.organization_id,
                    Contact.customer_id == customer_id,
                )
                .order_by(Contact.is_primary.desc(), Contact.created_at.asc())
            ).all()
        )

    def update_contact(self, contact_id: uuid.UUID, changes: dict[str, Any]) -> Contact:
        contact = self._contact(contact_id)
        for field, value in changes.items():
            if field in {"first_name", "last_name"} and value is None:
                raise ApplicationError("validation_error", 422)
        if changes.get("is_primary") is True:
            self._clear_primary_contact(contact.customer_id, except_id=contact.id)
        for field, value in changes.items():
            setattr(contact, field, value)
        contact.updated_at = datetime.now(UTC)
        self._commit()
        self.db.refresh(contact)
        return contact

    def delete_contact(self, contact_id: uuid.UUID) -> None:
        contact = self._contact(contact_id)
        self.db.delete(contact)
        self._commit()

    # ------------------------------------------------------------------
    # Internal customer notes
    # ------------------------------------------------------------------
    def create_note(self, customer_id: uuid.UUID, body: str) -> CustomerNote:
        self._customer(customer_id)
        note = CustomerNote(
            organization_id=self.organization_id,
            customer_id=customer_id,
            author_user_id=self.actor_id,
            body=body,
        )
        self.db.add(note)
        self._commit()
        self.db.refresh(note)
        return note

    def list_notes(self, customer_id: uuid.UUID) -> list[CustomerNote]:
        self._customer(customer_id)
        return list(
            self.db.scalars(
                select(CustomerNote)
                .where(
                    CustomerNote.organization_id == self.organization_id,
                    CustomerNote.customer_id == customer_id,
                    CustomerNote.deleted_at.is_(None),
                )
                .order_by(CustomerNote.created_at.desc())
            ).all()
        )

    def update_note(self, note_id: uuid.UUID, body: str) -> CustomerNote:
        note = self.db.scalar(
            select(CustomerNote).where(
                CustomerNote.id == note_id,
                CustomerNote.organization_id == self.organization_id,
                CustomerNote.deleted_at.is_(None),
            )
        )
        if note is None:
            raise self._not_found()
        # Notes are private internal records: only their author may edit them.
        if note.author_user_id != self.actor_id:
            raise ApplicationError("permission_denied", 403)
        note.body = body
        note.updated_at = datetime.now(UTC)
        self._commit()
        self.db.refresh(note)
        return note

    def delete_note(self, note_id: uuid.UUID) -> None:
        note = self.db.scalar(
            select(CustomerNote).where(
                CustomerNote.id == note_id,
                CustomerNote.organization_id == self.organization_id,
                CustomerNote.deleted_at.is_(None),
            )
        )
        if note is None:
            raise self._not_found()
        if note.author_user_id != self.actor_id:
            raise ApplicationError("permission_denied", 403)
        note.deleted_at = datetime.now(UTC)
        self._commit()

    # ------------------------------------------------------------------
    # Commercial opportunities
    # ------------------------------------------------------------------
    def create_deal(self, data: dict[str, Any]) -> Deal:
        customer_id = data["customer_id"]
        self._customer(customer_id)
        owner_id = data.get("owner_user_id") or self.actor_id
        self._ensure_active_member(owner_id)
        deal_data = dict(data)
        # A missing owner defaults to the authenticated member; never trust
        # a client-supplied creator or initial pipeline stage.
        deal_data.pop("owner_user_id", None)
        deal = Deal(
            organization_id=self.organization_id,
            created_by_user_id=self.actor_id,
            owner_user_id=owner_id,
            stage="PROSPECTING",
            **deal_data,
        )
        self.db.add(deal)
        self._commit()
        self.db.refresh(deal)
        return deal

    def list_deals(
        self,
        *,
        page: int,
        page_size: int,
        search: str | None = None,
        stage: str | None = None,
        owner_user_id: uuid.UUID | None = None,
        created_from: date | None = None,
        created_to: date | None = None,
        expected_close_from: date | None = None,
        expected_close_to: date | None = None,
        sort_by: str = "created_at",
        sort_order: str = "desc",
    ) -> dict[str, Any]:
        sort_columns = {
            "title": Deal.title,
            "amount": Deal.amount,
            "created_at": Deal.created_at,
            "updated_at": Deal.updated_at,
            "expected_close_date": Deal.expected_close_date,
        }
        statement = (
            select(Deal)
            .join(
                Customer,
                (Customer.id == Deal.customer_id)
                & (Customer.organization_id == Deal.organization_id),
            )
            .where(
                Deal.organization_id == self.organization_id,
                Customer.organization_id == self.organization_id,
            )
        )
        if search:
            pattern = f"%{search.strip()}%"
            statement = statement.where(
                or_(
                    Deal.title.ilike(pattern),
                    Deal.description.ilike(pattern),
                    Customer.name.ilike(pattern),
                )
            )
        if stage:
            statement = statement.where(Deal.stage == stage)
        if owner_user_id:
            statement = statement.where(Deal.owner_user_id == owner_user_id)
        if created_from:
            statement = statement.where(func.date(Deal.created_at) >= created_from)
        if created_to:
            statement = statement.where(func.date(Deal.created_at) <= created_to)
        if expected_close_from:
            statement = statement.where(Deal.expected_close_date >= expected_close_from)
        if expected_close_to:
            statement = statement.where(Deal.expected_close_date <= expected_close_to)

        total = self.db.scalar(select(func.count()).select_from(statement.subquery())) or 0
        column = sort_columns[sort_by]
        statement = statement.order_by(
            column.asc() if sort_order == "asc" else column.desc(),
            Deal.id.asc(),
        )
        records = self.db.scalars(statement.offset((page - 1) * page_size).limit(page_size)).all()
        return {"items": records, "pagination": _pagination(page, page_size, total)}

    def get_deal(self, deal_id: uuid.UUID) -> Deal:
        return self._deal(deal_id)

    def update_deal(self, deal_id: uuid.UUID, changes: dict[str, Any]) -> Deal:
        deal = self._deal(deal_id)
        if deal.stage in {"WON", "LOST"}:
            raise ApplicationError("resource_conflict", 409)
        if "customer_id" in changes:
            if changes["customer_id"] is None:
                raise ApplicationError("validation_error", 422)
            self._customer(changes["customer_id"])
        if "owner_user_id" in changes:
            if changes["owner_user_id"] is None:
                raise ApplicationError("validation_error", 422)
            self._ensure_active_member(changes["owner_user_id"])
        for field, value in changes.items():
            if field in {"title", "amount", "currency"} and value is None:
                raise ApplicationError("validation_error", 422)
            setattr(deal, field, value)
        deal.updated_at = datetime.now(UTC)
        self._commit()
        self.db.refresh(deal)
        return deal

    def transition_deal(self, deal_id: uuid.UUID, new_stage: str, lost_reason: str | None) -> Deal:
        deal = self._deal(deal_id)
        if new_stage not in ALLOWED_TRANSITIONS.get(deal.stage, set()):
            raise ApplicationError("resource_conflict", 409)
        if new_stage == "LOST" and not (lost_reason and lost_reason.strip()):
            raise ApplicationError("validation_error", 422)
        deal.stage = new_stage
        deal.lost_reason = lost_reason.strip() if lost_reason else None
        if new_stage in {"WON", "LOST"}:
            deal.actual_close_date = datetime.now(UTC).date()
        deal.updated_at = datetime.now(UTC)
        self._commit()
        self.db.refresh(deal)
        return deal

    def deal_metrics(self) -> dict[str, Any]:
        rows = self.db.execute(
            select(
                Deal.stage,
                Deal.currency,
                func.count(Deal.id),
                func.coalesce(func.sum(Deal.amount), 0),
            )
            .where(Deal.organization_id == self.organization_id)
            .group_by(Deal.stage, Deal.currency)
        ).all()
        open_count = won_count = lost_count = 0
        open_amount: dict[str, Decimal] = {}
        won_amount: dict[str, Decimal] = {}
        for stage, currency, count, amount in rows:
            if stage in OPEN_STAGES:
                open_count += count
                open_amount[currency] = open_amount.get(currency, Decimal("0")) + Decimal(amount)
            elif stage == "WON":
                won_count += count
                won_amount[currency] = won_amount.get(currency, Decimal("0")) + Decimal(amount)
            elif stage == "LOST":
                lost_count += count
        return {
            "open_count": open_count,
            "won_count": won_count,
            "lost_count": lost_count,
            "open_amount_by_currency": [
                {"currency": code, "amount": value} for code, value in sorted(open_amount.items())
            ],
            "won_amount_by_currency": [
                {"currency": code, "amount": value} for code, value in sorted(won_amount.items())
            ],
        }

    # ------------------------------------------------------------------
    # CSV export source records. The router serializes and neutralizes cells.
    # ------------------------------------------------------------------
    def export_customers(self, limit: int) -> list[Customer]:
        return list(
            self.db.scalars(
                select(Customer)
                .where(
                    Customer.organization_id == self.organization_id,
                    Customer.archived_at.is_(None),
                )
                .order_by(Customer.created_at.desc())
                .limit(limit)
            ).all()
        )

    def export_deals(self, limit: int) -> list[Deal]:
        return list(
            self.db.scalars(
                select(Deal)
                .where(Deal.organization_id == self.organization_id)
                .order_by(Deal.created_at.desc())
                .limit(limit)
            ).all()
        )
