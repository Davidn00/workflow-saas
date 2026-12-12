
# Stage 2 — Identity, Organizations, and Security

## 1. Overview

Stage 2 implements the identity, organization management,
authentication, and authorization foundation of WorkFlow SaaS.

The objective is to establish secure access before introducing
business modules such as CRM, task management, and workflows.

Architecture: modular monolith.

Backend: Python, FastAPI, SQLAlchemy 2.x and PostgreSQL.

## 2. Implemented modules

### 2.1 Identity

Responsibilities:

- User registration.
- Normalized email addresses.
- Argon2id password hashing.
- User account status.
- JWT access tokens.
- Persistent refresh sessions.
- Refresh token rotation.
- Refresh token replay detection.
- Session revocation.
- Email verification token lifecycle.
- Password recovery token lifecycle.
- Encrypted identity email outbox.

### 2.2 Preferences

Supported user preferences:

| Field | Allowed values |
|---|---|
| locale | en, es |
| theme | light, dark, system |

Preferences are stored per authenticated user.

### 2.3 Organizations

Responsibilities:

- Organization creation.
- Initial owner assignment.
- Organization listing.
- Multiple memberships per user.
- Invitation management.
- Invitation expiration.
- Pending memberships.
- Active memberships.
- Suspended memberships.
- Explicit organization selection.

### 2.4 Authorization

Role-based access control.

Built-in roles:

- OWNER
- ADMIN
- MANAGER
- MEMBER
- VIEWER

Permissions follow the resource:action convention.

Examples:

- customer:read
- customer:create
- task:assign
- organization:members:invite
- approval:decide

Authorization is evaluated by the backend.

### 2.5 Tenant isolation

The application uses a shared PostgreSQL database
and shared schema.

Organization-owned resources must include organization_id.

Organization context is selected using:

X-Organization-ID

The backend validates:

1. User authentication.
2. User account status.
3. Organization existence and status.
4. Active membership.
5. Required permission.
6. Organization scope of database operations.

## 3. Database entities

- users
- auth_sessions
- refresh_token_history
- one_time_tokens
- identity_email_outbox
- user_preferences
- organizations
- memberships
- organization_invitations
- roles
- permissions
- role_permissions

All schema modifications are versioned through Alembic.

## 4. Security decisions

### Password security

- Argon2id hashing.
- No plaintext password persistence.
- Password minimum length of 12 characters.
- Generic authentication errors.

### Session security

- Short-lived JWT access tokens.
- Opaque refresh tokens.
- SHA-256 token digests.
- Refresh token rotation.
- Replay detection.
- Session family revocation.
- Password reset revokes active sessions.

### Invitation security

- Cryptographically random invitation tokens.
- Token digests for validation.
- Encrypted delivery payloads.
- Expiration.
- Email ownership validation.
- Single-use acceptance.

### Tenant security

- Organization context is request-scoped.
- Suspended memberships are rejected.
- Queries must include organization_id.
- Related resources must share organization ownership.
- Cross-organization access is rejected.

## 5. API endpoints

### Authentication

- POST /api/v1/auth/register
- POST /api/v1/auth/login
- POST /api/v1/auth/refresh
- POST /api/v1/auth/logout
- POST /api/v1/auth/verify-email
- POST /api/v1/auth/password-reset/request
- POST /api/v1/auth/password-reset/confirm

### User

- GET /api/v1/users/me
- GET /api/v1/users/me/preferences
- PATCH /api/v1/users/me/preferences

### Organizations

- POST /api/v1/organizations
- GET /api/v1/organizations
- GET /api/v1/organizations/current/members
- POST /api/v1/organizations/current/invitations
- POST /api/v1/invitations/accept
- PATCH /api/v1/organizations/current/members/{id}/status
- PATCH /api/v1/organizations/current/members/{id}/role

## 6. Testing strategy

### Unit tests

- Password hashing and verification.
- Permission catalog.
- Role policies.
- Token generation and validation.
- Preference validation.

### API tests

- Registration.
- Duplicate registration.
- Login.
- Invalid credentials.
- User profile.
- Preferences.
- Error contracts.

### Security tests

- Missing authentication.
- Revoked sessions.
- Refresh token replay.
- Unauthorized organization selection.
- Suspended membership.
- Role escalation attempts.
- Invitation reuse.
- Expired tokens.

### Integration tests

Use PostgreSQL to verify:

- Database constraints.
- Transaction behavior.
- Row locking.
- Concurrent refresh requests.
- Organization isolation.
- Alembic migrations.

## 7. Local execution

Start infrastructure:

docker compose up -d postgres redis

Apply migrations:

cd backend
uv run alembic upgrade head

Initialize permissions:

uv run python -m app.modules.authorization.seed_cli

Run tests:

uv run pytest -v

Quality:

uv run ruff check .
uv run ruff format --check .
uv run mypy app

Run API:

uv run uvicorn app.main:app --reload

## 8. Known limitations

The following capabilities are prepared but require later integration:

- Actual email delivery through Celery and an email provider.
- Administrative platform support interface.
- Organization ownership transfer.
- PostgreSQL Row-Level Security.
- Advanced IP-based authentication rate limiting.
- Audit event persistence for all administrative actions.

These limitations must not be presented as implemented features.

## 9. Definition of Done

Stage 2 can be closed when:

- All identity models and migrations are applied.
- Registration and authentication tests pass.
- Refresh rotation and replay detection pass.
- Session revocation is verified.
- Organization creation assigns an owner.
- Multiple memberships work.
- Invitations and membership states work.
- Role and permission checks work.
- Cross-tenant access is rejected.
- PostgreSQL integration tests pass.
- Ruff and mypy pass.
- README and technical documentation are updated.

## 10. Next stage

Stage 3 — CRM and Commercial Data.

The next implementation will introduce:

- Customers.
- Contacts.
- Commercial opportunities.
- Customer ownership.
- Organization-scoped CRUD.
- Pagination.
- Filtering.
- Sorting.
- CSV export.

All CRM resources must use the organization security
foundation implemented in this stage.
