
# ADR 0001: Adopt a Modular Monolith

- Status: Accepted
- Date: 2026-10-29

## Context

WorkFlow SaaS requires identity management, organizations, CRM, tasks,
approval workflows, audit, and asynchronous processing.

The initial project must remain maintainable and practical to develop,
test, deploy, and explain as a portfolio project.

## Decision

Use a modular monolith with a Python/FastAPI REST API.

Organize application code by domain and separate HTTP handling,
business logic, configuration, and persistence.

Use PostgreSQL as the source of truth and Alembic for schema migrations.
Use Redis and Celery for background jobs when that stage is implemented.
Use React and TypeScript for the web frontend.

## Consequences

- The application is simpler to develop and deploy than a microservice system.
- Business rules can be tested without requiring HTTP endpoints.
- Domain boundaries must be maintained within the codebase.
- Modules must not introduce unnecessary abstractions.
- Services may be separated later only when a demonstrated requirement
  justifies the additional operational complexity.
