"""Versioned HTTP endpoints for the CRM domain."""

import csv
import io
import uuid
from collections.abc import Sequence
from datetime import date
from typing import Annotated, Literal

from fastapi import APIRouter, Depends, Query, Response, status
from fastapi.responses import StreamingResponse
from sqlalchemy.orm import Session

from app.core.exceptions import ApplicationError
from app.db.session import get_db
from app.modules.authorization.dependencies import require_permission
from app.modules.crm.schemas import (
    ContactCreate,
    ContactResponse,
    ContactUpdate,
    CustomerCreate,
    CustomerNoteCreate,
    CustomerNoteResponse,
    CustomerNoteUpdate,
    CustomerResponse,
    CustomerUpdate,
    DealCreate,
    DealMetricsResponse,
    DealResponse,
    DealStageUpdate,
    DealUpdate,
    Page,
)
from app.modules.crm.service import CRMService
from app.modules.identity.dependencies import CurrentUser
from app.modules.organizations.dependencies import OrganizationContext

router = APIRouter(tags=["CRM"])


def _service(
    db: Session,
    context: OrganizationContext,
    user_id: uuid.UUID,
) -> CRMService:
    """Construct the use-case service from validated request context."""
    return CRMService(db, context.organization.id, user_id)


def _csv_safe(value: object) -> str:
    """Neutralize spreadsheet formula injection in exported cell values."""
    text_value = "" if value is None else str(value)
    # Excel/LibreOffice may evaluate cells whose first non-whitespace
    # character is a formula operator. Prefixing an apostrophe forces text.
    probe = text_value.lstrip(" \t\r\n")
    if probe.startswith(("=", "+", "-", "@", "＝", "＋", "－", "＠")):
        return "'" + text_value
    return text_value


def _csv_response(
    filename: str,
    headers: Sequence[str],
    rows: Sequence[Sequence[object]],
) -> StreamingResponse:
    """Serialize bounded records into a downloadable UTF-8 CSV response."""
    buffer = io.StringIO(newline="")
    writer = csv.writer(buffer, lineterminator="\r\n")
    writer.writerow(headers)
    for row in rows:
        writer.writerow([_csv_safe(value) for value in row])
    payload = ("\ufeff" + buffer.getvalue()).encode("utf-8")
    return StreamingResponse(
        iter([payload]),
        media_type="text/csv; charset=utf-8",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )


# ----------------------------------------------------------------------
# Customers
# ----------------------------------------------------------------------
@router.post(
    "/customers",
    response_model=CustomerResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_customer(
    data: CustomerCreate,
    user: CurrentUser,
    context: OrganizationContext = Depends(require_permission("customer:create")),
    db: Session = Depends(get_db),
) -> CustomerResponse:
    customer = _service(db, context, user.id).create_customer(data.model_dump())
    return CustomerResponse.model_validate(customer)


@router.get("/customers", response_model=Page[CustomerResponse])
def list_customers(
    user: CurrentUser,
    context: OrganizationContext = Depends(require_permission("customer:read")),
    db: Session = Depends(get_db),
    page: Annotated[int, Query(ge=1)] = 1,
    page_size: Annotated[int, Query(ge=1, le=100)] = 20,
    search: Annotated[str | None, Query(max_length=200)] = None,
    customer_status: Annotated[Literal["ACTIVE", "INACTIVE"] | None, Query(alias="status")] = None,
    owner_user_id: uuid.UUID | None = None,
    created_from: date | None = None,
    created_to: date | None = None,
    sort_by: Literal["name", "created_at", "updated_at"] = "created_at",
    sort_order: Literal["asc", "desc"] = "desc",
) -> Page[CustomerResponse]:
    if created_from and created_to and created_from > created_to:
        raise ApplicationError("validation_error", 422)
    result = _service(db, context, user.id).list_customers(
        page=page,
        page_size=page_size,
        search=search,
        status=customer_status,
        owner_user_id=owner_user_id,
        created_from=created_from,
        created_to=created_to,
        sort_by=sort_by,
        sort_order=sort_order,
    )
    return Page[CustomerResponse](
        items=[CustomerResponse.model_validate(item) for item in result["items"]],
        pagination=result["pagination"],
    )


@router.get("/customers/{customer_id}", response_model=CustomerResponse)
def get_customer(
    customer_id: uuid.UUID,
    user: CurrentUser,
    context: OrganizationContext = Depends(require_permission("customer:read")),
    db: Session = Depends(get_db),
) -> CustomerResponse:
    customer = _service(db, context, user.id).get_customer(customer_id)
    return CustomerResponse.model_validate(customer)


@router.patch("/customers/{customer_id}", response_model=CustomerResponse)
def update_customer(
    customer_id: uuid.UUID,
    data: CustomerUpdate,
    user: CurrentUser,
    context: OrganizationContext = Depends(require_permission("customer:update")),
    db: Session = Depends(get_db),
) -> CustomerResponse:
    customer = _service(db, context, user.id).update_customer(
        customer_id,
        data.model_dump(exclude_unset=True),
    )
    return CustomerResponse.model_validate(customer)


@router.delete("/customers/{customer_id}", status_code=status.HTTP_204_NO_CONTENT)
def archive_customer(
    customer_id: uuid.UUID,
    user: CurrentUser,
    context: OrganizationContext = Depends(require_permission("customer:delete")),
    db: Session = Depends(get_db),
) -> Response:
    _service(db, context, user.id).archive_customer(customer_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)


# ----------------------------------------------------------------------
# Contacts
# ----------------------------------------------------------------------
@router.post(
    "/customers/{customer_id}/contacts",
    response_model=ContactResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_contact(
    customer_id: uuid.UUID,
    data: ContactCreate,
    user: CurrentUser,
    context: OrganizationContext = Depends(require_permission("contact:create")),
    db: Session = Depends(get_db),
) -> ContactResponse:
    contact = _service(db, context, user.id).create_contact(customer_id, data.model_dump())
    return ContactResponse.model_validate(contact)


@router.get(
    "/customers/{customer_id}/contacts",
    response_model=list[ContactResponse],
)
def list_contacts(
    customer_id: uuid.UUID,
    user: CurrentUser,
    context: OrganizationContext = Depends(require_permission("contact:read")),
    db: Session = Depends(get_db),
) -> list[ContactResponse]:
    records = _service(db, context, user.id).list_contacts(customer_id)
    return [ContactResponse.model_validate(item) for item in records]


@router.patch("/contacts/{contact_id}", response_model=ContactResponse)
def update_contact(
    contact_id: uuid.UUID,
    data: ContactUpdate,
    user: CurrentUser,
    context: OrganizationContext = Depends(require_permission("contact:update")),
    db: Session = Depends(get_db),
) -> ContactResponse:
    contact = _service(db, context, user.id).update_contact(
        contact_id,
        data.model_dump(exclude_unset=True),
    )
    return ContactResponse.model_validate(contact)


@router.delete("/contacts/{contact_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_contact(
    contact_id: uuid.UUID,
    user: CurrentUser,
    context: OrganizationContext = Depends(require_permission("contact:delete")),
    db: Session = Depends(get_db),
) -> Response:
    _service(db, context, user.id).delete_contact(contact_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)


# ----------------------------------------------------------------------
# Internal notes
# ----------------------------------------------------------------------
@router.post(
    "/customers/{customer_id}/notes",
    response_model=CustomerNoteResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_customer_note(
    customer_id: uuid.UUID,
    data: CustomerNoteCreate,
    user: CurrentUser,
    context: OrganizationContext = Depends(require_permission("customer:note:create")),
    db: Session = Depends(get_db),
) -> CustomerNoteResponse:
    note = _service(db, context, user.id).create_note(customer_id, data.body)
    return CustomerNoteResponse.model_validate(note)


@router.get(
    "/customers/{customer_id}/notes",
    response_model=list[CustomerNoteResponse],
)
def list_customer_notes(
    customer_id: uuid.UUID,
    user: CurrentUser,
    context: OrganizationContext = Depends(require_permission("customer:note:read")),
    db: Session = Depends(get_db),
) -> list[CustomerNoteResponse]:
    records = _service(db, context, user.id).list_notes(customer_id)
    return [CustomerNoteResponse.model_validate(item) for item in records]


@router.patch("/customer-notes/{note_id}", response_model=CustomerNoteResponse)
def update_customer_note(
    note_id: uuid.UUID,
    data: CustomerNoteUpdate,
    user: CurrentUser,
    context: OrganizationContext = Depends(require_permission("customer:note:update")),
    db: Session = Depends(get_db),
) -> CustomerNoteResponse:
    note = _service(db, context, user.id).update_note(note_id, data.body)
    return CustomerNoteResponse.model_validate(note)


@router.delete("/customer-notes/{note_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_customer_note(
    note_id: uuid.UUID,
    user: CurrentUser,
    context: OrganizationContext = Depends(require_permission("customer:note:delete")),
    db: Session = Depends(get_db),
) -> Response:
    _service(db, context, user.id).delete_note(note_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)


# ----------------------------------------------------------------------
# Commercial opportunities
# ----------------------------------------------------------------------
@router.post("/deals", response_model=DealResponse, status_code=status.HTTP_201_CREATED)
def create_deal(
    data: DealCreate,
    user: CurrentUser,
    context: OrganizationContext = Depends(require_permission("deal:create")),
    db: Session = Depends(get_db),
) -> DealResponse:
    deal = _service(db, context, user.id).create_deal(data.model_dump())
    return DealResponse.model_validate(deal)


@router.get("/deals", response_model=Page[DealResponse])
def list_deals(
    user: CurrentUser,
    context: OrganizationContext = Depends(require_permission("deal:read")),
    db: Session = Depends(get_db),
    page: Annotated[int, Query(ge=1)] = 1,
    page_size: Annotated[int, Query(ge=1, le=100)] = 20,
    search: Annotated[str | None, Query(max_length=200)] = None,
    stage: Literal["PROSPECTING", "QUALIFICATION", "PROPOSAL", "NEGOTIATION", "WON", "LOST"]
    | None = None,
    owner_user_id: uuid.UUID | None = None,
    created_from: date | None = None,
    created_to: date | None = None,
    expected_close_from: date | None = None,
    expected_close_to: date | None = None,
    sort_by: Literal[
        "title", "amount", "created_at", "updated_at", "expected_close_date"
    ] = "created_at",
    sort_order: Literal["asc", "desc"] = "desc",
) -> Page[DealResponse]:
    if created_from and created_to and created_from > created_to:
        raise ApplicationError("validation_error", 422)
    if expected_close_from and expected_close_to and expected_close_from > expected_close_to:
        raise ApplicationError("validation_error", 422)
    result = _service(db, context, user.id).list_deals(
        page=page,
        page_size=page_size,
        search=search,
        stage=stage,
        owner_user_id=owner_user_id,
        created_from=created_from,
        created_to=created_to,
        expected_close_from=expected_close_from,
        expected_close_to=expected_close_to,
        sort_by=sort_by,
        sort_order=sort_order,
    )
    return Page[DealResponse](
        items=[DealResponse.model_validate(item) for item in result["items"]],
        pagination=result["pagination"],
    )


@router.get("/deals/metrics", response_model=DealMetricsResponse)
def get_deal_metrics(
    user: CurrentUser,
    context: OrganizationContext = Depends(require_permission("deal:read")),
    db: Session = Depends(get_db),
) -> DealMetricsResponse:
    result = _service(db, context, user.id).deal_metrics()
    return DealMetricsResponse.model_validate(result)


@router.get("/deals/{deal_id}", response_model=DealResponse)
def get_deal(
    deal_id: uuid.UUID,
    user: CurrentUser,
    context: OrganizationContext = Depends(require_permission("deal:read")),
    db: Session = Depends(get_db),
) -> DealResponse:
    deal = _service(db, context, user.id).get_deal(deal_id)
    return DealResponse.model_validate(deal)


@router.patch("/deals/{deal_id}", response_model=DealResponse)
def update_deal(
    deal_id: uuid.UUID,
    data: DealUpdate,
    user: CurrentUser,
    context: OrganizationContext = Depends(require_permission("deal:update")),
    db: Session = Depends(get_db),
) -> DealResponse:
    deal = _service(db, context, user.id).update_deal(
        deal_id,
        data.model_dump(exclude_unset=True),
    )
    return DealResponse.model_validate(deal)


@router.post("/deals/{deal_id}/stage", response_model=DealResponse)
def transition_deal(
    deal_id: uuid.UUID,
    data: DealStageUpdate,
    user: CurrentUser,
    context: OrganizationContext = Depends(require_permission("deal:update")),
    db: Session = Depends(get_db),
) -> DealResponse:
    deal = _service(db, context, user.id).transition_deal(
        deal_id,
        data.stage,
        data.lost_reason,
    )
    return DealResponse.model_validate(deal)


# ----------------------------------------------------------------------
# Bounded CSV exports
# ----------------------------------------------------------------------
@router.get("/exports/customers.csv", include_in_schema=True)
def export_customers(
    user: CurrentUser,
    context: OrganizationContext = Depends(require_permission("customer:export")),
    db: Session = Depends(get_db),
    limit: Annotated[int, Query(ge=1, le=10000)] = 5000,
) -> StreamingResponse:
    records = _service(db, context, user.id).export_customers(limit)
    rows = [
        [
            item.id,
            item.name,
            item.customer_type,
            item.status,
            item.industry,
            item.website,
            item.email,
            item.phone,
            item.owner_user_id,
            item.created_at.isoformat(),
            item.updated_at.isoformat(),
        ]
        for item in records
    ]
    return _csv_response(
        "customers.csv",
        [
            "id",
            "name",
            "customer_type",
            "status",
            "industry",
            "website",
            "email",
            "phone",
            "owner_user_id",
            "created_at",
            "updated_at",
        ],
        rows,
    )


@router.get("/exports/deals.csv", include_in_schema=True)
def export_deals(
    user: CurrentUser,
    context: OrganizationContext = Depends(require_permission("deal:export")),
    db: Session = Depends(get_db),
    limit: Annotated[int, Query(ge=1, le=10000)] = 5000,
) -> StreamingResponse:
    records = _service(db, context, user.id).export_deals(limit)
    rows = [
        [
            item.id,
            item.customer_id,
            item.title,
            item.stage,
            item.amount,
            item.currency,
            item.owner_user_id,
            item.expected_close_date,
            item.actual_close_date,
            item.created_at.isoformat(),
        ]
        for item in records
    ]
    return _csv_response(
        "deals.csv",
        [
            "id",
            "customer_id",
            "title",
            "stage",
            "amount",
            "currency",
            "owner_user_id",
            "expected_close_date",
            "actual_close_date",
            "created_at",
        ],
        rows,
    )
