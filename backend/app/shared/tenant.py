"""Shared utilities for organization-scoped database operations."""

import uuid
from typing import Any, cast

from sqlalchemy import Select
from sqlalchemy.sql import ColumnElement


def organization_filter(
    model: type,
    organization_id: uuid.UUID,
) -> ColumnElement[bool]:
    """Build an organization ownership predicate.

    Only use this helper with ORM models that explicitly declare
    an organization_id column.
    """

    if not hasattr(model, "organization_id"):
        raise TypeError(f"{model.__name__} is not an organization-scoped model.")

    return cast(
        ColumnElement[bool],
        model.organization_id == organization_id,
    )


def scope_query[T: tuple[Any, ...]](
    statement: Select[T],
    model: type,
    organization_id: uuid.UUID,
) -> Select[T]:
    """Apply mandatory organization filtering to an ORM query."""

    return statement.where(organization_filter(model, organization_id))
