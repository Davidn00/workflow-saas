# Stage 3 — CRM and Commercial Model

## 1. Objective and status

Stage 3 introduces the first complete organization-owned business domain:
customers, contacts, internal notes, commercial opportunities, search,
pagination, metrics, and CSV exports.

**Implementation status:** CRM source files, migration, RBAC additions,
API registration, documentation, and API tests have been added. The stage
must not be marked production-verified until the migration and tests have
been run against the project's actual PostgreSQL environment.

## 2. Architecture

The CRM follows the existing modular-monolith conventions:

```text
FastAPI router
    |
    v
Authentication + active organization context
    |
    v
require_permission(...)
    |
    v
CRMService
    |
    v
SQLAlchemy models and PostgreSQL
```

- `router.py` owns HTTP routes, status codes, query parameters, and CSV output.
- `schemas.py` owns request validation and response contracts.
- `service.py` owns business rules, tenant scoping, and transactions.
- `models.py` owns persistence constraints and indexes.
- `db/base.py` imports CRM models so Alembic can discover the metadata.

The CRM uses the existing `CurrentUser`, `OrganizationContext`,
`require_permission`, and `get_db` dependencies. It does not introduce a new
tenant header or authentication mechanism.

## 3. Data model

### Customer

- `organization_id` identifies the tenant.
- `created_by_user_id` is derived from the authenticated actor.
- `owner_user_id` is optional and must be an active organization member.
- `name` is the display name.
- `normalized_name` is a Unicode-normalized, case-folded duplicate key.
- `customer_type`: `COMPANY` or `PERSON`.
- `status`: `ACTIVE` or `INACTIVE`.
- `archived_at` implements logical archive.
- `created_at` and `updated_at` record lifecycle timestamps.

An active customer name is unique within its organization. The database uses a
partial unique index on `(organization_id, normalized_name)` where
`archived_at IS NULL`. Archived customer names can be reused.

### Contact

A contact belongs to exactly one customer and organization. It stores
first name, last name, optional email, phone, job title, and primary-contact
flag. Email is unique per customer when provided. A partial unique index
allows at most one primary contact per customer.

### Customer note

A note belongs to a customer and organization. The author is derived from the
authenticated user. Notes are internal records; only their author can update
or logically delete them. `deleted_at` preserves the record lifecycle.

### Deal

A deal belongs to one customer and organization. It records title, description,
decimal amount, three-letter uppercase currency code, owner, creator, expected close
date, actual close date, and stage.

Deal owner and creator must be members of the same organization. Amounts are
non-negative and use `NUMERIC(14, 2)`. Monetary metrics are grouped by currency;
the service never adds USD and MXN as if they were the same unit.

## 4. Tenant integrity

All CRM queries filter by the validated `OrganizationContext.organization.id`.

Composite foreign keys additionally enforce:

- Customer creator and owner must be members of the same organization.
- Contact customer and creator must belong to the same organization.
- Note customer and author must belong to the same organization.
- Deal customer, creator, and owner must belong to the same organization.

A request for a resource outside the active organization returns `404` to
avoid disclosing whether the foreign identifier exists.

These relational constraints are a second line of defense; application-level
tenant filters remain mandatory.

## 5. Business rules

### Customers

- Create, retrieve, update, and archive.
- Archiving sets `status=INACTIVE` and `archived_at`; it does not physically
  delete the row.
- Archived customers are omitted from ordinary list and detail queries.
- Duplicate detection is case-insensitive, Unicode-normalized, and scoped to
  the organization.
- An archived name can be reused.
- A supplied owner must have an active membership in the organization.
- Creator identity is never accepted from the request payload.

### Contacts

- A contact must reference a non-archived customer in the active organization.
- Email is optional and normalized to lowercase.
- A customer can have at most one primary contact.
- Contact updates cannot move a contact to another customer or organization.

### Internal notes

- Notes are created under a customer.
- Author identity is taken from the authenticated user.
- Only the author can update or logically delete their note.
- Note read/create/update/delete operations have separate permissions.

### Commercial pipeline

Stages:

1. `PROSPECTING`
2. `QUALIFICATION`
3. `PROPOSAL`
4. `NEGOTIATION`
5. `WON`
6. `LOST`

Allowed transitions:

| Current stage | Allowed next stages |
|---|---|
| PROSPECTING | QUALIFICATION, LOST |
| QUALIFICATION | PROSPECTING, PROPOSAL, LOST |
| PROPOSAL | QUALIFICATION, NEGOTIATION, LOST |
| NEGOTIATION | PROPOSAL, WON, LOST |
| WON | None |
| LOST | None |

`WON` and `LOST` are terminal states. A closed deal cannot be reopened or
edited through the ordinary deal update endpoint. Moving to `LOST` requires a
non-empty reason. Closing a deal records `actual_close_date`.

A newly created deal always starts at `PROSPECTING`; clients cannot choose an
initial stage in the create payload.

## 6. Permissions

The existing permission catalog is extended; existing permission identifiers
are not duplicated.

| Permission | Operation |
|---|---|
| `customer:read` | Read customers |
| `customer:create` | Create customers |
| `customer:update` | Update customers |
| `customer:delete` | Archive customers |
| `customer:export` | Export customers |
| `customer:note:read` | Read internal notes |
| `customer:note:create` | Create internal notes |
| `customer:note:update` | Update own notes |
| `customer:note:delete` | Logically delete own notes |
| `contact:read` | Read contacts |
| `contact:create` | Create contacts |
| `contact:update` | Update contacts |
| `contact:delete` | Delete contacts |
| `deal:read` | Read opportunities and metrics |
| `deal:create` | Create opportunities |
| `deal:update` | Update opportunities and pipeline stage |
| `deal:export` | Export opportunities |

Role policies remain centralized in `authorization/permissions.py`.
`OWNER` receives all catalogued permissions. `ADMIN` receives all except
organization deletion. `MANAGER` receives customer/deal export and note
management. `MEMBER` can read/create notes but cannot update or delete them.
`VIEWER` can read notes only.

Run the idempotent authorization seed command after updating the catalog.

## 7. API endpoints

All routes are under `/api/v1` and require a bearer token plus
`X-Organization-ID`.

### Customers

- `POST /customers`
- `GET /customers`
- `GET /customers/{customer_id}`
- `PATCH /customers/{customer_id}`
- `DELETE /customers/{customer_id}` — logical archive

Customer list filters:

- `search` — name or email.
- `status` — `ACTIVE` or `INACTIVE`.
- `owner_user_id`.
- `created_from` and `created_to`.
- `sort_by` — `name`, `created_at`, or `updated_at`.
- `sort_order` — `asc` or `desc`.

### Contacts

- `POST /customers/{customer_id}/contacts`
- `GET /customers/{customer_id}/contacts`
- `PATCH /contacts/{contact_id}`
- `DELETE /contacts/{contact_id}`

### Notes

- `POST /customers/{customer_id}/notes`
- `GET /customers/{customer_id}/notes`
- `PATCH /customer-notes/{note_id}`
- `DELETE /customer-notes/{note_id}` — logical deletion

### Deals

- `POST /deals`
- `GET /deals`
- `GET /deals/{deal_id}`
- `PATCH /deals/{deal_id}`
- `POST /deals/{deal_id}/stage`
- `GET /deals/metrics`

Deal list filters:

- `search` — deal title, description, or customer name.
- `stage`.
- `owner_user_id`.
- `created_from` and `created_to`.
- `expected_close_from` and `expected_close_to`.
- `sort_by` — `title`, `amount`, `created_at`, `updated_at`, or
  `expected_close_date`.
- `sort_order` — `asc` or `desc`.

### CSV exports

- `GET /exports/customers.csv`
- `GET /exports/deals.csv`

Exports require their dedicated permission and are scoped to the active
organization. The `limit` query parameter is bounded between 1 and 10,000
(default 5,000). CSV values are neutralized when the first non-whitespace
character is a spreadsheet formula operator.

The endpoint returns UTF-8 CSV with a BOM to improve spreadsheet compatibility.
The export is generated synchronously and bounded; asynchronous export jobs
and expiring download URLs belong to the later asynchronous-processing stage.

## 8. Pagination and ordering

List endpoints use the shared contract:

```json
{
  "items": [],
  "pagination": {
    "page": 1,
    "page_size": 20,
    "total": 0,
    "total_pages": 0
  }
}
```

- `page` is one-based and must be at least 1.
- `page_size` is between 1 and 100; default is 20.
- Sorting uses endpoint-specific allowlists.
- Unknown sort fields are rejected by request validation.
- SQL expressions are never accepted from the client.

## 9. Database migration

Migration:

`backend/migrations/versions/a3c9e2f71b40_add_crm_domain.py`

Revision:

- `revision = a3c9e2f71b40`
- `down_revision = e55d651e312d`

It creates `customers`, `contacts`, `customer_notes`, and `deals`, including
indexes, check constraints, partial unique indexes, and composite foreign keys.

The CRM schemas use Pydantic `EmailStr`. `email-validator` is therefore a
runtime dependency (it was previously listed only in the development group).
Regenerate the lock file after the `pyproject.toml` change:

```bash
uv lock
uv sync
```

Apply the migration from `backend/`:

```bash
uv run alembic upgrade head
```

After the migration, synchronize newly added permissions:

```bash
uv run python -m app.modules.authorization.seed_cli
```

## 10. Tests and verification

CRM API tests are in `backend/tests/api/test_crm.py`.

They cover:

- Customer creation, duplicate prevention, update, archive, and name reuse.
- Standard pagination and allowlisted sorting.
- Contact and note creation.
- Deal creation and valid/invalid pipeline transitions.
- Currency-aware metrics.
- CSV formula neutralization.
- Cross-organization reads and relationship creation.

Run focused tests:

```bash
cd backend
uv run pytest tests/api/test_crm.py -v
```

Run the complete suite and static checks:

```bash
uv run pytest -v
uv run ruff check .
uv run ruff format --check .
uv run mypy app
```

The project's fast API test fixture uses SQLite. Before production closure,
run the Alembic migration and integration checks against PostgreSQL as well.
In particular, verify composite foreign keys, partial unique indexes,
transaction rollback, and tenant isolation using PostgreSQL.

## 11. Definition of Done

- [x] Customer, contact, note, and deal models implemented.
- [x] CRM request and response schemas implemented.
- [x] Application service contains business rules and tenant-scoped queries.
- [x] Dedicated RBAC permissions added.
- [x] CRM router registered in API v1.
- [x] Alembic migration added after the current Stage 2 head.
- [x] Customer duplicate prevention and logical archive implemented.
- [x] Pipeline transitions and currency-aware metrics implemented.
- [x] Bounded CSV exports and formula neutralization implemented.
- [x] API tests added for CRM behavior and cross-tenant access.
- [x] Root README, Stage 1 documentation, and Stage 3 documentation updated.
- [ ] Apply migration against the developer's PostgreSQL database.
- [ ] Run the complete test suite with the project's locked dependencies.
- [ ] Run Ruff and mypy without errors.
- [ ] Verify tenant constraints and export behavior against PostgreSQL.
- [ ] Confirm the final migration revision and commit the completed stage.

**Closure rule:** Stage 3 is implementation-complete but is not considered
fully verified until all unchecked verification items above pass.