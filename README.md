# WorkFlow SaaS

Multi-tenant business operations platform for customer relationship management,
team coordination, and approval workflows.

> Portfolio project focused on backend engineering, secure multi-tenancy,
> relational integrity, REST API design, automated testing, and cloud-ready architecture.

## Contents

- [Product overview](#product-overview)
- [Architecture](#architecture)
- [Technology stack](#technology-stack)
- [Repository structure](#repository-structure)
- [Implemented capabilities](#implemented-capabilities)
- [Local development](#local-development)
- [API documentation](#api-documentation)
- [Testing and code quality](#testing-and-code-quality)
- [Security model](#security-model)
- [Documentation](#documentation)
- [Roadmap and project status](#roadmap-and-project-status)

## Product overview

WorkFlow SaaS gives small businesses a centralized workspace to manage:

- Customers, contacts, and internal customer notes.
- Commercial opportunities and sales pipeline stages.
- Team members, responsibilities, and tasks.
- Configurable workflows and approval requests.
- Audit trails, notifications, and asynchronous operations.
- Organization-level user preferences.
- Future AI-assisted retrieval and business operations.

The product is designed as a **modular monolith**. Business rules remain in
application services; FastAPI routers are responsible for HTTP contracts and
dependency wiring.

## Architecture

React + TypeScript
       |
       v
FastAPI API v1
  |
  ├── Identity
  ├── Organizations
  ├── Authorization / RBAC
  ├── CRM
  ├── Tasks
  ├── Workflows / Approvals
  ├── Audit
  ├── Notifications
  ├── Background Jobs
  └── Exports
       |
       ├── PostgreSQL
       |    ├── Business Data
       |    ├── Background Jobs
       |    ├── Transactional Outbox
       |    ├── Email Deliveries
       |    └── Export Artifacts
       |
       └── Redis / Celery
            |
            ├── Default Worker
            ├── Notification Worker
            ├── Export Worker
            ├── Outbox Worker
            ├── Reminder Worker
            ├── AI Worker
            └── Celery Beat

### Multi-tenancy

The MVP uses a shared PostgreSQL database and shared schema. Organization-owned
records contain `organization_id`. The active organization is selected with
`X-Organization-ID` and validated against the authenticated user's active
membership.

CRM relationships use composite foreign keys that include `organization_id`.
This prevents a customer, contact, note, deal, or member reference from
crossing organization boundaries at the database level.

## Technology stack

### Backend

### Backend

- Python 3.12+
- FastAPI
- Pydantic v2
- SQLAlchemy 2.x
- PostgreSQL
- Alembic
- Redis
- Celery
- Celery Beat
- Jinja2
- SMTP / TLS
- OpenPyXL
- Pytest
- HTTPX
- Ruff
- mypy
- uv

## Frontend

The WorkFlow SaaS frontend is a React and TypeScript application
built with Vite.

### Technology

- React
- TypeScript
- Vite
- React Router
- Tailwind CSS
- shadcn/ui
- TanStack Query
- Axios
- React Hook Form
- Zod
- i18next

### Features

- User authentication.
- Organization selection.
- Permission-aware navigation.
- Customer relationship management.
- Commercial opportunities.
- Task management.
- Approval workflows.
- Organization administration.
- Audit visualization.
- Spanish and English localization.
- Light, dark and system themes.

### Development

From the repository root:

```bash
cd frontend

npm install

npm run dev

### Infrastructure

- Docker and Docker Compose
- GitHub Actions
- AWS
- Terraform

### Planned AI capabilities

- LLM provider abstraction.
- Retrieval-augmented generation using PostgreSQL/pgvector.
- Tool calling through existing domain services.
- Human confirmation for write operations.
- Evaluation datasets, guardrails, and usage observability.

AI features are roadmap items, not part of the current CRM implementation.

## Repository structure

```text
workflow-saas/
├── backend/
│   ├── app/
│   │   ├── api/v1/
│   │   ├── core/
│   │   ├── db/
│   │   ├── modules/
│   │   │   ├── authorization/
│   │   │   ├── crm/
│   │   │   ├── identity/
│   │   │   ├── organizations/
│   │   │   └── preferences/
│   │   │   └── crm/
│   │   │   ├── tasks/
│   │   │   │   ├── __init__.py
│   │   │   │   ├── models.py
│   │   │   │   ├── schemas.py
│   │   │   │   ├── service.py
│   │   │   │   └── router.py
|   │   │   ├── workflows/
|   │   │   │   ├── __init__.py
    │   │   │   ├── models.py
    │   │   │   ├── schemas.py
    │   │   │   ├── conditions.py
    │   │   │   ├── service.py
    │   │   │   ├── approval_service.py
    │   │   │   ├── router.py
    │   │   │   └── approval_router.py
    │   │   │
    │   │   ├── audit/
    │   │   │   ├── __init__.py
    │   │   │   ├── models.py
    │   │   │   ├── schemas.py
    │   │   │   ├── service.py
    │   │   │   └── router.py
        |   ├── jobs/
        │   ├── outbox/
        │   ├── notifications/
        │   │   └── templates/
        │   │       ├── es/
        │   │       └── en/
        │   └── exports/
        └── workers/
          ├── celery_app.py
          └── beat_schedule.py
│   │   └── shared/
│   ├── migrations/versions/
│   ├── tests/
│   │   ├── api/
│   │   ├── integration/
│   │   ├── security/
│   │   └── unit/
│   └── pyproject.toml
├── frontend/
├── docs/
│   ├── adr/
│   ├── architecture/
│   ├── deployment/
│   ├── security/
│   ├── stage1.md
│   ├── stage2.md
│   └── stage3.md
├── infra/
├── .github/workflows/
├── docker-compose.yml
├── .env.example
├── CONTRIBUTING.md
└── README.md
frontend/
├── public/
│   └── theme-init.js
├── src/
│   ├── app/
│   │   ├── providers/
│   │   ├── router/
│   │   └── layouts/
│   ├── components/
│   │   ├── ui/
│   │   ├── common/
│   │   ├── feedback/
│   │   └── navigation/
│   ├── features/
│   │   ├── auth/
│   │   ├── organizations/
│   │   ├── dashboard/
│   │   ├── crm/
│   │   ├── tasks/
│   │   ├── approvals/
│   │   ├── members/
│   │   └── audit/
│   ├── hooks/
│   ├── i18n/
│   │   ├── locales/
│   │   │   ├── es/
│   │   │   └── en/
│   │   └── index.ts
│   ├── lib/
│   │   ├── api/
│   │   ├── auth/
│   │   ├── preferences/
│   │   ├── permissions/
│   │   └── utils/
│   ├── providers/
│   ├── styles/
│   ├── types/
│   └── main.tsx
├── components.json
├── package.json
├── tsconfig.json
├── vite.config.ts
└── ...
```

## Implemented capabilities

### Stage 1 — Foundations and architecture

- Product requirements and user stories.
- Modular-monolith architecture decision.
- Backend and frontend repository layout.
- Python dependency management and environment configuration.
- Docker Compose infrastructure.
- SQLAlchemy session and Alembic migration setup.
- Versioned FastAPI application.
- Centralized application errors and health endpoints.
- CI and code-quality configuration.

### Stage 2 — Identity, organizations, and security

- User registration and authentication.
- Argon2id password hashing.
- JWT access tokens and rotating refresh sessions.
- Refresh-token replay detection and session revocation.
- Password recovery and email-verification token lifecycle.
- Persistent locale and theme preferences.
- Organizations, memberships, and invitations.
- Built-in roles and granular permissions.
- Organization context via `X-Organization-ID`.
- Security tests for unauthorized organization access.

### Stage 3 — CRM and commercial model

- Customer creation, retrieval, update, and logical archive.
- Case-insensitive duplicate prevention per organization.
- Customer contacts and internal notes.
- Commercial deals with an explicit sales pipeline.
- Organization-scoped filters, pagination, and allowlisted sorting.
- Currency-aware open and won opportunity metrics.
- Bounded CSV exports with spreadsheet-formula neutralization.
- Composite foreign keys for tenant-safe relationships.

### Stage 4 — Task management and business rules

- Organization-scoped task management.
- Task creators and active-member assignments.
- Optional customer and commercial opportunity relationships.
- Task priorities, due dates, and explicit status transitions.
- Manager/member authorization and resource ownership checks.
- Completion requirements and controlled reopening.
- Task comments and append-only application history.
- Optimistic concurrency using SQLAlchemy version tracking.
- Personal and team operational views.
- Priority, assignee, status, and due-date filters.
- Overdue task detection.

### Stage 5 — Workflows, Approvals, and Audit

- Organization-scoped configurable workflow definitions.
- Declarative workflow conditions with safe evaluation.
- Sequential approval steps and assigned approvers.
- Immutable published workflow versions.
- New workflow revisions without modifying historical publications.
- Approval requests instantiated from published snapshots.
- Approval lifecycle: PENDING, APPROVED, REJECTED, CANCELLED.
- Approval expiration and cancellation.
- Individual approval decisions and chronological history.
- Active membership and assigned-approver validation.
- Optimistic concurrency and transactional locking.
- Atomic approval decisions and audit event persistence.
- Organization-scoped audit event queries.
- Audit filters by actor, resource, action, outcome, and date.
- Sensitive metadata sanitization.
- PostgreSQL triggers protecting published versions,
  approval decisions, and audit events.
- Audit integration with workflows, approvals, tasks,
  and organization membership changes.

### Stage 6 — Asynchronous Processing and Integrations

- Celery workers running independently from FastAPI.
- Redis-backed task broker and result backend.
- Dedicated queues for notifications, exports, reminders,
  outbox processing, and future AI indexing.
- Persistent background job tracking in PostgreSQL.
- Job validation, execution limits, retries, and error tracking.
- Transactional outbox for reliable event publication.
- Idempotent event consumers.
- Localized transactional email templates in Spanish and English.
- SMTP integration with environment-managed credentials.
- Identity email delivery for verification and password recovery.
- Organization invitation email delivery.
- Task assignment and approval decision notifications.
- Persistent email delivery tracking.
- Background CSV and XLSX exports.
- Organization-scoped export authorization.
- Private temporary file storage with expiration.
- Scheduled task deadline reminders.
- Periodic cleanup of expired export files.


## Stage 8 — Intelligent AI Assistants

WorkFlow SaaS includes an AI architecture designed around
security, verifiability and controlled execution.

### LLM Gateway

- Provider-independent LLM client.
- Local Ollama inference.
- Deterministic mock provider for tests.
- Versioned Spanish and English prompts.
- Structured Pydantic outputs.
- Token and request limits.
- Usage telemetry and organization quotas.

### RAG

- PostgreSQL with pgvector.
- Asynchronous Celery indexing.
- Customer and CRM knowledge retrieval.
- Task and comment indexing.
- Hybrid vector and text retrieval.
- Organization-scoped retrieval.
- Permission-aware citations.
- Persistent conversations and messages.

### AI Agents

- CRM Copilot.
- Task Assistant.
- Approvals Assistant.
- Pydantic-validated tools.
- Existing domain-service integration.
- Bounded tool execution.
- Human-confirmed action proposals.
- Idempotent execution and audit events.

### Security

- Organization isolation.
- Resource-level authorization.
- Prompt injection defenses.
- Source citation validation.
- No model-generated SQL.
- No autonomous write operations.
- No autonomous approval decisions.

### Frontend

- React conversational interface.
- SSE streaming.
- Cancellation.
- Source citations.
- Proposal previews.
- User feedback.
- Spanish and English translations.
- Light, dark and system themes.

### Evaluation and observability

- RAG evaluation datasets.
- Citation validation tests.
- Prompt injection tests.
- Tenant isolation tests.
- Tool authorization tests.
- AI usage and latency monitoring.

### Local AI setup

Start PostgreSQL, Redis and Ollama:

```bash
docker compose up -d postgres redis ollama
```

Download the chat and embedding models:

```bash
docker compose exec ollama ollama pull qwen2.5:3b
docker compose exec ollama ollama pull nomic-embed-text
```

Apply database migrations:

```bash
cd backend
uv run alembic upgrade head
```

Start the API and dedicated AI worker using the
existing Celery configuration.

See `docs/ai/` for architecture, security, evaluation,
operations and known limitations.


## Local development

### Prerequisites

- Python 3.12+
- `uv`
- Docker Desktop
- Node.js LTS and npm
- Git

### 1. Clone the repository

```bash
git clone https://github.com/Davidn00/workflow-saas.git
cd workflow-saas
```

### 2. Configure environment variables

Copy `.env.example` to `.env`. Configure local PostgreSQL and Redis credentials.
Never commit `.env` or production secrets.

### 3. Start infrastructure

```bash
docker compose up -d postgres redis
docker compose ps
```

### 4. Install backend dependencies

```bash
cd backend
uv lock
uv sync
```

### 5. Apply database migrations

```bash
uv run alembic upgrade head
```

### 6. Seed built-in roles and permissions

Run this after migrations and whenever the permission catalog changes:

```bash
uv run python -m app.modules.authorization.seed_cli
```

The seed operation is idempotent. It creates missing permissions and role
assignments without replacing existing organization data.

# Apply database migrations.
cd backend
uv run alembic upgrade head

# Seed RBAC permissions.
uv run python -m app.modules.authorization.seed_cli

# Start the API.
uv run uvicorn app.main:app --reload

# Start general workers in another terminal.
uv run celery -A app.workers.celery_app:celery_app worker \
    --loglevel=INFO \
    --queues=default,notifications,outbox,reminders

# Start export workers.
uv run celery -A app.workers.celery_app:celery_app worker \
    --loglevel=INFO \
    --queues=exports

# Start AI worker.
uv run celery -A app.workers.celery_app:celery_app worker \
    --loglevel=INFO \
    --queues=ai

# Start Celery Beat.
uv run celery -A app.workers.celery_app:celery_app beat \
    --loglevel=INFO

The API is available at:

- API root: <http://127.0.0.1:8000/>
- Swagger UI: <http://127.0.0.1:8000/docs>
- ReDoc: <http://127.0.0.1:8000/redoc>
- OpenAPI: <http://127.0.0.1:8000/openapi.json>


## Production initialization and deployment

The production Docker Compose configuration includes a dedicated
`db-init` service responsible for preparing the database before
the application starts.

This service performs two operations:

1. Applies all pending Alembic migrations.
2. Initializes the built-in RBAC roles and permissions.

The initialization runs before the API and background workers.

### Deploy or update the application

Pull the production images:

```bash
docker compose \
  --env-file .env.production \
  -f docker-compose.production.yml \
  pull
```

Start the production services:

```bash
docker compose \
  --env-file .env.production \
  -f docker-compose.production.yml \
  up -d
```

### Verify database initialization

Check the initialization logs:

```bash
docker compose \
  --env-file .env.production \
  -f docker-compose.production.yml \
  logs db-init
```

Check the running services:

```bash
docker compose \
  --env-file .env.production \
  -f docker-compose.production.yml \
  ps
```

The `db-init` container should finish successfully
(exit code 0).

### Manually rerun initialization

If necessary, database initialization can be executed again:

```bash
docker compose \
  --env-file .env.production \
  -f docker-compose.production.yml \
  run --rm db-init
```

Both operations are designed to be safe to repeat:
Alembic applies only pending migrations, and the authorization
seed creates missing records without deleting organization data.

### Production database safety

Before applying migrations to an existing production database,
create a database backup.

Never execute database migrations concurrently from multiple
API instances. The dedicated `db-init` service is responsible
for this operation.


## API documentation

All endpoints are versioned under `/api/v1`.

### CRM endpoints

| Method | Endpoint | Permission |
|---|---|---|
| POST | `/customers` | `customer:create` |
| GET | `/customers` | `customer:read` |
| GET | `/customers/{customer_id}` | `customer:read` |
| PATCH | `/customers/{customer_id}` | `customer:update` |
| DELETE | `/customers/{customer_id}` | `customer:delete` |
| POST | `/customers/{customer_id}/contacts` | `contact:create` |
| GET | `/customers/{customer_id}/contacts` | `contact:read` |
| PATCH | `/contacts/{contact_id}` | `contact:update` |
| DELETE | `/contacts/{contact_id}` | `contact:delete` |
| POST | `/customers/{customer_id}/notes` | `customer:note:create` |
| GET | `/customers/{customer_id}/notes` | `customer:note:read` |
| PATCH | `/customer-notes/{note_id}` | `customer:note:update` |
| DELETE | `/customer-notes/{note_id}` | `customer:note:delete` |
| POST | `/deals` | `deal:create` |
| GET | `/deals` | `deal:read` |
| GET | `/deals/{deal_id}` | `deal:read` |
| PATCH | `/deals/{deal_id}` | `deal:update` |
| POST | `/deals/{deal_id}/stage` | `deal:update` |
| GET | `/deals/metrics` | `deal:read` |
| GET | `/exports/customers.csv` | `customer:export` |
| GET | `/exports/deals.csv` | `deal:export` |

Organization-scoped endpoints require both a valid bearer token and the
`X-Organization-ID` header.

### Standard pagination

List responses use:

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

`page` starts at 1. `page_size` is limited to 100. Sorting fields are
allowlisted by each endpoint; arbitrary SQL expressions are never accepted.

## Testing and code quality

From `backend/`:

```bash
uv run pytest -v
uv run pytest tests/api/test_crm.py -v
uv run ruff check .
uv run ruff format --check .
uv run mypy app
```

The CRM API tests cover customer rules, pagination, contacts, notes, pipeline
transitions, metrics, CSV formula neutralization, and cross-organization access.

SQLite-backed API tests provide fast feedback. PostgreSQL integration tests
remain necessary to verify production-dialect constraints, transaction behavior,
and migrations.

## Security model

- Authentication is required for protected operations.
- Organization context is validated against an active membership.
- RBAC permissions are checked server-side.
- Every CRM query includes the active organization scope.
- Composite foreign keys protect tenant relationships in the database.
- User IDs for creators/authors are derived from the authenticated user.
- Customer archive and note deletion are logical operations.
- CSV exports require explicit permissions and enforce a maximum row count.
- CSV cells beginning with spreadsheet formula operators are neutralized.
- Public demos must use synthetic data.
- Task creators and assignees must belong to the active organization.
- Task assignment requires an active membership.
- Member and manager task operations have different authorization rules.
- Task transitions are validated by the backend.
- Completion requires an explicit completion note.
- Reopening and cancellation require additional permissions.
- Task updates use optimistic concurrency to prevent lost updates.
- Comments and history are organization-scoped.
- History records are created in the same transaction as relevant changes.
- Workflow definitions are organization-scoped.
- Published workflow versions cannot be modified or deleted.
- Approval requests reference immutable workflow versions.
- Approvers must have active organization memberships.
- Only the assigned approver can decide the active step.
- Approval execution is sequential.
- Duplicate decisions are prevented by application rules
  and database constraints.
- Approval requests use optimistic concurrency.
- Approval decisions and audit events are append-only.
- Audit metadata is sanitized before persistence.
- Audit queries always enforce organization isolation.
- PostgreSQL triggers reject historical record mutations.

Never commit `.env`, credentials, API keys, certificates, production data, or
virtual environments.

## Documentation

- [`docs/PRODUCT_REQUIREMENTS.md`](docs/PRODUCT_REQUIREMENTS.md)
- [`docs/USER_STORIES.md`](docs/USER_STORIES.md)
- [`docs/API_CONVENTIONS.md`](docs/API_CONVENTIONS.md)
- [`docs/architecture/0001-modular-monolith.md`](docs/architecture/0001-modular-monolith.md)
- [`docs/security/THREAT_MODEL.md`](docs/security/THREAT_MODEL.md)
- [`docs/stage1.md`](docs/stage1.md)
- [`docs/stage2.md`](docs/stage2.md)
- [`docs/stage3.md`](docs/stage3.md)
- [`docs/stage4.md`](docs/stage4.md)
- [`docs/stage5.md`](docs/stage5.md)
- [Stage 6 — Asynchronous Processing and Integrations](docs/stage6.md)
- [`CONTRIBUTING.md`](CONTRIBUTING.md)

## Roadmap and project status

The product roadmap contains nine stages:

1. Foundations and architecture.
2. Identity, organizations, and security.
3. CRM and commercial model.
4. Task management and business rules.
5. Workflows, approvals, and audit.
6. Asynchronous processing and integrations.
7. Frontend.
8. AI assistants.
9. Production readiness and portfolio.

| Stage | Status |
|---|---|
| 1. Foundations and architecture | Implemented |
| 2. Identity, organizations, and security | Implemented |
| 3. CRM and commercial model | Implemented; verification documented |
| 4. Task management and business rules | Implemented; verification documented |
| 5. Workflows, approvals, and audit | Implementation added; verification pending |
| 6–9 | Planned |

## License

License selection pending.