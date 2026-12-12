# Stage 1 — Foundations and Architecture

## 1. Objective

Establish a reproducible, maintainable foundation for WorkFlow SaaS before
implementing identity, organization security, and business domains.

The stage follows the product blueprint: a modular monolith with a versioned
FastAPI API, relational persistence, explicit contracts, centralized errors,
and a reproducible local development environment.

## 2. Product and engineering decisions

### Product scope

WorkFlow SaaS is a multi-tenant business operations platform. Each organization
has an isolated workspace for customers, employees, tasks, and approval
processes. The initial implementation prioritizes a secure end-to-end MVP rather
than broad but shallow CRUD functionality.

### Architectural decisions

- Modular monolith; microservices are not justified for the initial scope.
- PostgreSQL is the system of record.
- Redis is reserved for cache and asynchronous workloads, not relational truth.
- FastAPI exposes REST endpoints under `/api/v1`.
- SQLAlchemy 2.x owns relational persistence.
- Alembic versions every schema change.
- Routers translate HTTP to application services.
- Application services own business rules and transaction boundaries.
- Pydantic schemas define request and response contracts.
- Errors use a stable `error.code` and a localized message.
- Organization isolation and authorization are mandatory cross-cutting concerns.

## 3. Repository and environment

The repository separates:

- `backend/` — FastAPI application, persistence, migrations, and tests.
- `frontend/` — React and TypeScript client.
- `docs/` — product, architecture, security, and stage documentation.
- `infra/` — infrastructure and deployment assets.
- `.github/workflows/` — continuous integration.

The backend uses Python 3.12+, `uv`, Ruff, pytest, and mypy. Environment
configuration is loaded through Pydantic Settings. Secrets belong in local
environment files and must never be committed.

## 4. Local infrastructure and persistence

Docker Compose defines the local infrastructure services, including
PostgreSQL and Redis.

SQLAlchemy provides the declarative base and database session factory.
Alembic uses `backend/app/db/base.py` to import model metadata and manage
versioned schema migrations.

The database is the authoritative store for business records. Redis is not a
replacement for relational constraints or transactions.

## 5. API foundation

The FastAPI application is initialized in `backend/app/main.py`.

The API v1 router is registered at `/api/v1`. The base application includes:

- Health and readiness endpoints.
- Pydantic Settings configuration.
- Centralized application exception handlers.
- Stable error codes.
- Structured application logging.
- Generated OpenAPI documentation.

### Error contract

```json
{
  "error": {
    "code": "resource_not_found",
    "message": "The requested resource was not found."
  }
}
```

The `error.code` is stable and suitable for frontend translation. The message
may be localized using `Accept-Language`.

## 6. API conventions

- Collection endpoints use plural nouns.
- Resource identifiers are UUIDs.
- List endpoints use one-based `page` and bounded `page_size`.
- Default page size is 20; maximum page size is 100.
- Sorting and filtering fields must be allowlisted.
- Request and response payloads use explicit Pydantic schemas.
- Expected application errors use the centralized error response format.
- Database schema changes require Alembic migrations.

## 7. Quality and reproducibility

The repository includes:

- Docker Compose for local dependencies.
- A pinned backend dependency lock.
- Ruff for linting and formatting.
- pytest for automated tests.
- mypy for static type checking.
- GitHub Actions CI configuration.
- `.env.example` and `.gitignore`.

The exact checks are documented in the root README and backend README.

## 8. Delivered foundation

The repository contains the initial FastAPI application, API v1 router,
configuration, database session management, Alembic environment, health
endpoints, Docker Compose infrastructure, and CI configuration.

The stage's initial implementation is the base used by Stage 2 (identity and
security) and Stage 3 (CRM).

## 9. Definition of Done

- [x] Repository separated into backend, frontend, docs, and infrastructure.
- [x] Python environment and dependency management configured.
- [x] FastAPI application and API v1 routing established.
- [x] Pydantic Settings configured.
- [x] SQLAlchemy declarative base and session factory created.
- [x] Alembic migration environment configured.
- [x] PostgreSQL and Redis defined for local development.
- [x] Centralized application errors and health endpoints implemented.
- [x] Ruff, pytest, mypy, and CI configuration included.
- [x] Root README and stage documentation maintained.

## 10. Next stage

Stage 2 — Identity, Organizations, and Security.

The next stage introduces user authentication, sessions, organization
membership, invitations, RBAC, and request-scoped organization context. The
CRM must rely on those security primitives rather than implementing a second
authentication or tenant-selection mechanism.