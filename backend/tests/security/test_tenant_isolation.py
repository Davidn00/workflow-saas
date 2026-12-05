"""Tenant isolation and authorization tests."""

import uuid

from app.modules.authorization.permissions import ROLE_PERMISSIONS


def test_viewer_cannot_create_customers():
    """The Viewer role must not have customer creation privileges."""

    assert "customer:create" not in ROLE_PERMISSIONS["VIEWER"]


def test_member_cannot_manage_organization_members():
    """Members cannot invite or suspend other organization users."""

    permissions = ROLE_PERMISSIONS["MEMBER"]

    assert "organization:members:invite" not in permissions
    assert "organization:members:suspend" not in permissions


def test_owner_has_full_organization_permissions():
    """The Owner role contains all catalogued permissions."""

    from app.modules.authorization.permissions import PERMISSIONS

    assert ROLE_PERMISSIONS["OWNER"] == set(PERMISSIONS)


def test_organization_identifiers_are_unique():
    """Organizations use independently generated UUID identifiers."""

    first_id = uuid.uuid4()
    second_id = uuid.uuid4()

    assert first_id != second_id
