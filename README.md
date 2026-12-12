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

```text
React + TypeScript
       |
       | HTTPS / REST
       v
FastAPI API v1
  ├── Identity and Authentication
  ├── Organizations and Memberships
  ├── Authorization / RBAC
  ├── CRM
  ├── Tasks                         (planned)
  ├── Workflows and Approvals       (planned)
  ├── Audit                         (planned)
  └── Notifications / Exports
       |
       ├── PostgreSQL (system of record)
       └── Redis / Celery (asynchronous work; later stage)
```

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

- Python 3.12+
- FastAPI and Pydantic v2
- SQLAlchemy 2.x
- PostgreSQL and Alembic
- Redis and Celery (asynchronous processing stage)
- Pytest and HTTPX
- Ruff and mypy
- `uv` for dependency and environment management

### Frontend

- React
- TypeScript
- Vite
- Tailwind CSS
- shadcn/ui
- i18next / react-i18next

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

Stage 3 code is documented in [`docs/stage3.md`](docs/stage3.md).
Run the migration and verification commands before treating the stage as
closed in a production environment.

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

### 7. Run the API

```bash
uv run uvicorn app.main:app --reload
```

The API is available at:

- API root: <http://127.0.0.1:8000/>
- Swagger UI: <http://127.0.0.1:8000/docs>
- ReDoc: <http://127.0.0.1:8000/redoc>
- OpenAPI: <http://127.0.0.1:8000/openapi.json>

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
| 3. CRM and commercial model | Code and tests added; environment verification required |
| 4–9 | Planned |

## License

License selection pending.