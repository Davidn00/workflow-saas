
# ADR 0001: Adopt a Modular Monolith

- Status: Accepted
- Date: 2026-11-27

## Context

WorkFlow SaaS requires identity management, organizations, CRM, tasks,
approval workflows, audit, asynchronous processing, user preferences,
and AI assistants.

The application must remain maintainable, practical to develop, test,
deploy, and explain as a portfolio project.

## Decision

Use a modular monolith with a Python/FastAPI REST API and a React +
TypeScript frontend.

Backend code uses a `src` layout and separates:

- HTTP routers and request/response schemas.
- Application services and business rules.
- Domain modules.
- Database models and persistence.
- Configuration, errors, and observability.

Use PostgreSQL as the source of truth and Alembic for schema migrations.
Use Redis and Celery for background jobs when that stage is implemented.

Use React, TypeScript, Vite, i18next, and Tailwind CSS for the web
interface. The interface supports Spanish/English and light/dark/system
themes.

AI assistants are an application layer. They use existing authorized
services and never bypass organization isolation or user permissions.
Write operations require explicit human confirmation.

## Consequences

- The application is simpler to develop and deploy than microservices.
- Business rules can be tested without HTTP endpoints.
- Domain boundaries must be maintained within the codebase.
- PostgreSQL remains the source of truth.
- Redis is not used as the primary store for business data.
- AI provider integrations are encapsulated behind an application
  gateway.
- Services may be separated later only when a demonstrated requirement
  justifies the operational complexity.
