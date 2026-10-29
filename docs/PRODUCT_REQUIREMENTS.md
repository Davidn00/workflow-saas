
# WorkFlow SaaS — Product Requirements

## 1. Product vision

WorkFlow SaaS is a multi-tenant business operations platform for small
companies. It centralizes customer management, task coordination,
team responsibilities, and approval workflows.

The product will demonstrate production-oriented software engineering,
including explicit business rules, secure authorization, relational
integrity, asynchronous processing, automated testing, and deployment.

## 2. MVP scope

### Identity and organizations
- Register and authenticate users.
- Create organizations and establish an initial owner.
- Support users belonging to multiple organizations.
- Manage memberships and invitations.
- Enforce organization-scoped access.

### Authorization
- Define roles and resource-level permissions.
- Validate active membership on protected operations.
- Enforce authorization on the backend.

### Customer relationship management
- Manage customers and contacts.
- Track commercial opportunities and their stages.
- Provide search, filtering, pagination, and CSV export.

### Task management
- Create and assign tasks.
- Define priorities, due dates, and valid status transitions.
- Maintain comments and relevant change history.

### Workflows and approvals
- Define and publish workflow versions.
- Create approval requests from published versions.
- Authorize approval decisions.
- Prevent duplicate or incompatible decisions.

### Audit and background processing
- Record relevant business and security events.
- Process notifications and exports asynchronously.
- Track failures and support controlled retries.

### Dashboard
- Display customer, task, approval, and activity metrics.

## 3. Initial user roles

- Platform Admin: controlled platform-level administration.
- Organization Owner: organization ownership and configuration.
- Organization Admin: permitted operational administration.
- Manager: team coordination and approval review.
- Member: authorized customer and task operations.
- Viewer: read-only access to permitted resources.

Authorization must depend on permissions and resource context,
not only on the role name.

## 4. Core business rules

1. Every organization-owned resource must have an organization context.
2. Users may belong to multiple organizations.
3. Access requires valid authentication and appropriate authorization.
4. Suspended memberships must not authorize protected operations.
5. Related resources must belong to the same organization.
6. Task status changes must follow explicitly allowed transitions.
7. Published workflow versions must not be changed retroactively.
8. Approval decisions must be authorized and transactionally consistent.
9. Relevant operations must generate auditable events.
10. Background retries must not duplicate business effects.
11. Secrets, passwords, and recovery tokens must not appear in logs.
12. Data exports must enforce authorization and protect against spreadsheet
    formula injection.

## 5. Non-functional requirements

- Security by default and least privilege.
- Relational integrity and transactional consistency.
- Modular architecture and explicit dependencies.
- Reproducible local development.
- Automated tests and static analysis.
- Structured logging and health checks.
- Consistent API errors and documented contracts.
- No real personal data in public demonstrations.

## 6. API conventions

- Base path: /api/v1
- JSON request and response bodies unless otherwise documented.
- 201 Created for successful resource creation.
- 204 No Content for successful operations without a response body.
- 401 Unauthorized for missing or invalid authentication.
- 403 Forbidden for denied access when resource concealment is not used.
- 404 Not Found for missing or intentionally concealed resources.
- 409 Conflict for state, uniqueness, or concurrency conflicts.
- 422 Unprocessable Entity for semantic input validation errors.
- List endpoints will use consistent pagination and allowlisted filters.

## 7. Initial acceptance criteria

- A developer can clone the repository and follow its setup instructions.
- Configuration is provided through environment variables.
- The API exposes versioned routes and OpenAPI documentation.
- PostgreSQL schema changes are managed through Alembic.
- Health endpoints distinguish application health from dependency readiness.
- Tests run locally and can be automated in CI.
- No credentials or environment-specific secrets are committed.

## 8. Out of scope for the initial MVP

- Subscription billing and payment processing.
- Microservices and Kubernetes.
- Advanced analytics beyond core operational metrics.
- Complex external integrations.
- High-availability infrastructure before the core application is verified.

## 9. Definition of Done

A feature is complete when its implementation, relevant tests,
quality checks, documentation, and acceptance criteria have been reviewed.
Database changes must include appropriate migrations.
Security-sensitive features must include negative authorization tests.
