"""API-level tests for CRM business rules and tenant boundaries."""

import uuid

from sqlalchemy import select

from app.modules.authorization.models import Role
from app.modules.organizations.models import Membership


def create_workspace(client, email: str, organization_name: str):
    """Register a user, authenticate, and create their initial organization."""
    client.post(
        "/api/v1/auth/register",
        json={
            "email": email,
            "password": "SecurePassword123!",
            "full_name": "CRM Test User",
        },
    )
    login = client.post(
        "/api/v1/auth/login",
        json={"email": email, "password": "SecurePassword123!"},
    )
    assert login.status_code == 200
    token = login.json()["access_token"]
    headers = {"Authorization": f"Bearer {token}"}
    organization = client.post(
        "/api/v1/organizations",
        headers=headers,
        json={"name": organization_name},
    )
    assert organization.status_code == 201
    headers["X-Organization-ID"] = organization.json()["id"]
    return headers


def create_customer(client, headers, name="Acme Corporation"):
    response = client.post(
        "/api/v1/customers",
        headers=headers,
        json={"name": name, "customer_type": "COMPANY"},
    )
    return response


def test_customer_crud_archive_and_name_reuse(client):
    headers = create_workspace(client, "crm-one@example.com", "CRM One")

    created = create_customer(client, headers)
    assert created.status_code == 201
    customer_id = created.json()["id"]
    assert created.json()["created_by_user_id"]

    # Duplicate names are rejected case-insensitively inside the tenant.
    duplicate = create_customer(client, headers, "  ACME   CORPORATION ")
    assert duplicate.status_code == 409

    updated = client.patch(
        f"/api/v1/customers/{customer_id}",
        headers=headers,
        json={"industry": "Technology"},
    )
    assert updated.status_code == 200
    assert updated.json()["industry"] == "Technology"

    archived = client.delete(f"/api/v1/customers/{customer_id}", headers=headers)
    assert archived.status_code == 204

    hidden = client.get(f"/api/v1/customers/{customer_id}", headers=headers)
    assert hidden.status_code == 404

    # Archived customer names may be reused.
    replacement = create_customer(client, headers, "Acme Corporation")
    assert replacement.status_code == 201


def test_customer_list_pagination_and_allowlisted_sort(client):
    headers = create_workspace(client, "crm-list@example.com", "CRM List")
    for name in ("Gamma", "Alpha", "Beta"):
        assert create_customer(client, headers, name).status_code == 201

    response = client.get(
        "/api/v1/customers?page=1&page_size=2&sort_by=name&sort_order=asc",
        headers=headers,
    )
    assert response.status_code == 200
    body = response.json()
    assert len(body["items"]) == 2
    assert body["items"][0]["name"] == "Alpha"
    assert body["pagination"] == {
        "page": 1,
        "page_size": 2,
        "total": 3,
        "total_pages": 2,
    }

    invalid_sort = client.get(
        "/api/v1/customers?sort_by=organization_id",
        headers=headers,
    )
    assert invalid_sort.status_code == 422


def test_contacts_and_internal_notes_are_scoped_to_customer(client):
    headers = create_workspace(client, "crm-relations@example.com", "CRM Relations")
    customer = create_customer(client, headers).json()
    customer_id = customer["id"]

    contact = client.post(
        f"/api/v1/customers/{customer_id}/contacts",
        headers=headers,
        json={
            "first_name": "Ada",
            "last_name": "Lovelace",
            "email": "ADA@example.com",
            "job_title": "CTO",
            "is_primary": True,
        },
    )
    assert contact.status_code == 201
    assert contact.json()["email"] == "ada@example.com"

    notes = client.post(
        f"/api/v1/customers/{customer_id}/notes",
        headers=headers,
        json={"body": "Confidential commercial discussion."},
    )
    assert notes.status_code == 201
    assert notes.json()["author_user_id"]
    assert notes.json()["customer_id"] == customer_id

    listed = client.get(
        f"/api/v1/customers/{customer_id}/notes",
        headers=headers,
    )
    assert listed.status_code == 200
    assert len(listed.json()) == 1


def test_deal_pipeline_and_currency_metrics(client):
    headers = create_workspace(client, "crm-deals@example.com", "CRM Deals")
    customer = create_customer(client, headers).json()

    created = client.post(
        "/api/v1/deals",
        headers=headers,
        json={
            "customer_id": customer["id"],
            "title": "Annual software contract",
            "amount": "12500.50",
            "currency": "usd",
        },
    )
    assert created.status_code == 201
    deal_id = created.json()["id"]
    assert created.json()["stage"] == "PROSPECTING"
    assert created.json()["amount"] == "12500.50"
    assert created.json()["currency"] == "USD"

    # The API only allows explicit, valid stage transitions.
    invalid = client.post(
        f"/api/v1/deals/{deal_id}/stage",
        headers=headers,
        json={"stage": "WON"},
    )
    assert invalid.status_code == 409

    for stage in ("QUALIFICATION", "PROPOSAL", "NEGOTIATION", "WON"):
        transition = client.post(
            f"/api/v1/deals/{deal_id}/stage",
            headers=headers,
            json={"stage": stage},
        )
        assert transition.status_code == 200

    reopened = client.post(
        f"/api/v1/deals/{deal_id}/stage",
        headers=headers,
        json={"stage": "PROSPECTING"},
    )
    assert reopened.status_code == 409

    metrics = client.get("/api/v1/deals/metrics", headers=headers)
    assert metrics.status_code == 200
    assert metrics.json()["won_count"] == 1
    assert metrics.json()["open_count"] == 0
    assert metrics.json()["won_amount_by_currency"] == [{"currency": "USD", "amount": "12500.50"}]


def test_csv_export_neutralizes_formula_cells(client):
    headers = create_workspace(client, "crm-export@example.com", "CRM Export")
    assert create_customer(client, headers, '=HYPERLINK("https://evil.test")').status_code == 201

    response = client.get("/api/v1/exports/customers.csv", headers=headers)
    assert response.status_code == 200
    assert response.headers["content-type"].startswith("text/csv")
    assert b"'=HYPERLINK" in response.content


def test_crm_resources_are_not_visible_across_organizations(client):
    headers_a = create_workspace(client, "crm-tenant-a@example.com", "Tenant A")
    headers_b = create_workspace(client, "crm-tenant-b@example.com", "Tenant B")

    customer_a = create_customer(client, headers_a, "Tenant A Customer")
    assert customer_a.status_code == 201
    customer_id = customer_a.json()["id"]

    # Tenant B cannot retrieve Tenant A's customer by guessing its UUID.
    foreign_read = client.get(f"/api/v1/customers/{customer_id}", headers=headers_b)
    assert foreign_read.status_code == 404

    # Tenant B cannot create a child relationship under Tenant A's customer.
    foreign_contact = client.post(
        f"/api/v1/customers/{customer_id}/contacts",
        headers=headers_b,
        json={"first_name": "Foreign", "last_name": "Contact"},
    )
    assert foreign_contact.status_code == 404

    # Tenant A's resource is not returned in Tenant B's collection.
    foreign_list = client.get("/api/v1/customers", headers=headers_b)
    assert foreign_list.status_code == 200
    assert foreign_list.json()["pagination"]["total"] == 0


def test_viewer_can_read_but_cannot_create_internal_notes(client, db_session):
    """Internal-note permissions are separate from general customer access."""
    owner_headers = create_workspace(client, "crm-note-viewer-owner@example.com", "Notes RBAC")
    customer = create_customer(client, owner_headers).json()

    register = client.post(
        "/api/v1/auth/register",
        json={
            "email": "crm-note-viewer@example.com",
            "password": "SecurePassword123!",
            "full_name": "Read Only User",
        },
    )
    assert register.status_code == 201
    login = client.post(
        "/api/v1/auth/login",
        json={
            "email": "crm-note-viewer@example.com",
            "password": "SecurePassword123!",
        },
    )
    viewer_role = db_session.scalar(select(Role).where(Role.code == "VIEWER"))
    db_session.add(
        Membership(
            organization_id=uuid.UUID(owner_headers["X-Organization-ID"]),
            user_id=uuid.UUID(register.json()["id"]),
            role_id=viewer_role.id,
            status="ACTIVE",
        )
    )
    db_session.commit()

    viewer_headers = {
        "Authorization": f"Bearer {login.json()['access_token']}",
        "X-Organization-ID": owner_headers["X-Organization-ID"],
    }

    read_response = client.get(
        f"/api/v1/customers/{customer['id']}/notes",
        headers=viewer_headers,
    )
    create_response = client.post(
        f"/api/v1/customers/{customer['id']}/notes",
        headers=viewer_headers,
        json={"body": "A viewer must not create notes."},
    )

    assert read_response.status_code == 200
    assert create_response.status_code == 403


def test_internal_note_can_only_be_edited_by_its_author(client, db_session):
    """Even an otherwise authorized organization owner cannot edit another author's note."""
    author_headers = create_workspace(
        client,
        "crm-note-author@example.com",
        "Notes Author Policy",
    )
    customer = create_customer(client, author_headers).json()
    note = client.post(
        f"/api/v1/customers/{customer['id']}/notes",
        headers=author_headers,
        json={"body": "Original internal note."},
    ).json()

    register = client.post(
        "/api/v1/auth/register",
        json={
            "email": "crm-note-other-owner@example.com",
            "password": "SecurePassword123!",
            "full_name": "Another Owner",
        },
    )
    login = client.post(
        "/api/v1/auth/login",
        json={
            "email": "crm-note-other-owner@example.com",
            "password": "SecurePassword123!",
        },
    )
    owner_role = db_session.scalar(select(Role).where(Role.code == "OWNER"))
    db_session.add(
        Membership(
            organization_id=uuid.UUID(author_headers["X-Organization-ID"]),
            user_id=uuid.UUID(register.json()["id"]),
            role_id=owner_role.id,
            status="ACTIVE",
        )
    )
    db_session.commit()

    other_owner_headers = {
        "Authorization": f"Bearer {login.json()['access_token']}",
        "X-Organization-ID": author_headers["X-Organization-ID"],
    }
    response = client.patch(
        f"/api/v1/customer-notes/{note['id']}",
        headers=other_owner_headers,
        json={"body": "Attempted unauthorized edit."},
    )
    assert response.status_code == 403
