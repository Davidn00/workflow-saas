
# WorkFlow SaaS — Product Requirements

**Document version:** 1.1  
**Status:** Approved baseline for Stage 1  
**Product:** Multi-tenant business operations platform

## 1. Product vision

WorkFlow SaaS is a multi-tenant business operations platform for small
companies. It centralizes customer management, team responsibilities,
task coordination, and approval workflows in an organization-scoped
workspace.

The platform is designed to demonstrate production-oriented software
engineering: explicit business rules, secure authorization, relational
integrity, asynchronous processing, automated testing, observability,
and applied AI capabilities.

The application will support Spanish and English, light/dark/system
themes, and intelligent assistants that operate strictly within the
current user's permissions and organization context.

## 2. MVP scope

### 2.1 Identity and organizations
- Register and authenticate users.
- Create organizations and establish an initial owner.
- Support users belonging to multiple organizations.
- Manage memberships and invitations.
- Select an active organization for each protected operation.
- Enforce organization-scoped access.

### 2.2 Authorization
- Define roles and resource-level permissions.
- Validate active membership on protected operations.
- Enforce authorization on the backend.
- Prevent privilege escalation and cross-organization access.

### 2.3 Customer relationship management
- Manage customers and contacts.
- Track commercial opportunities and their stages.
- Provide search, filtering, pagination, and CSV export.

### 2.4 Task management
- Create and assign tasks.
- Define priorities, due dates, and valid status transitions.
- Maintain comments and relevant change history.

### 2.5 Workflows and approvals
- Define and publish workflow versions.
- Create approval requests from published versions.
- Authorize approval decisions.
- Prevent duplicate or incompatible decisions.
- Preserve the workflow version used by each request.

### 2.6 Audit and background processing
- Record relevant business and security events.
- Process notifications and exports asynchronously.
- Track failures and support controlled retries.
- Prevent duplicate business effects during retries.

### 2.7 Dashboard
- Display customer, task, approval, and activity metrics.

### 2.8 Preferences
- Support Spanish (`es`) and English (`en`).
- Support light (`light`), dark (`dark`), and system (`system`) themes.
- Persist preferences locally for anonymous visitors.
- Synchronize preferences with the authenticated user profile.
- Localize dates, numbers, currencies, emails, and API error messages.

### 2.9 AI assistants
- Workspace Assistant: natural-language questions over authorized
  organization data, with citations.
- CRM Copilot: customer summaries and suggested next actions.
- Task Assistant: task summaries and proposed task creation.
- Approvals Assistant: summarize approval requests; it must never
  approve or reject a request autonomously.
- All write operations must be proposed and explicitly confirmed by
  the user.
- AI tools must use the current user's permissions.
- Organizations must be able to enable or disable AI assistants.
- Usage must be subject to quotas and observability.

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
12. Data exports must enforce authorization and protect against
    spreadsheet formula injection.
13. AI retrieval must filter data by organization and user permissions
    before sending context to a model.
14. AI-generated write operations must require explicit human
    confirmation.
15. AI assistants must never make approval decisions autonomously.
16. AI action proposals must expire and must not execute more than once.
17. User locale must be `es` or `en`.
18. User theme must be `light`, `dark`, or `system`.

## 5. Non-functional requirements

- Security by default and least privilege.
- Relational integrity and transactional consistency.
- Modular architecture and explicit dependencies.
- Reproducible local development.
- Automated tests and static analysis.
- Structured logging and health checks.
- Consistent API errors and documented contracts.
- No real personal data in public demonstrations.
- No secrets in source code, logs, or model prompts.
- AI usage limits, timeouts, token accounting, and cost observability.
- Translation catalogs must not contain missing or unused keys.
- Theme changes must not cause a visible initial-render flash.

## 6. API conventions

- Base path: `/api/v1`.
- JSON request and response bodies unless otherwise documented.
- Resource names use plural nouns.
- Use `snake_case` for JSON properties.
- Use UUIDs for externally exposed resource identifiers.
- Use UTC timestamps in ISO 8601 format.
- Use `201 Created` for successful resource creation.
- Use `204 No Content` for successful operations without a body.
- Use `400 Bad Request` for malformed requests.
- Use `401 Unauthorized` for missing or invalid authentication.
- Use `403 Forbidden` for denied access when resource concealment
  is not used.
- Use `404 Not Found` for missing or intentionally concealed resources.
- Use `409 Conflict` for state, uniqueness, or concurrency conflicts.
- Use `422 Unprocessable Entity` for validation failures.
- Use `429 Too Many Requests` for rate or quota limits.
- Use `500 Internal Server Error` for unexpected failures.
- Use `503 Service Unavailable` when a required dependency is unavailable.

### 6.1 Pagination

List endpoints will use offset pagination initially:

- `page`: one-based page number; default `1`.
- `page_size`: default `20`; minimum `1`; maximum `100`.
- `sort_by`: optional allowlisted field.
- `sort_order`: `asc` or `desc`.

Response envelope:

    {
      "items": [],
      "pagination": {
        "page": 1,
        "page_size": 20,
        "total_items": 0,
        "total_pages": 0
      }
    }

Filters and sorting fields must be allowlisted. Arbitrary SQL fragments
must never be accepted.

### 6.2 Error contract

All application errors must use a stable machine-readable code.

    {
      "error": {
        "code": "resource_not_found",
        "message": "The requested resource was not found.",
        "details": {}
      }
    }

- `error.code` is stable and independent of the selected language.
- `error.message` is localized according to `Accept-Language`.
- `error.details` is optional and must not expose secrets.
- Validation errors must use a consistent structure.
- Internal exceptions must not expose stack traces or database details.

Initial error codes:

- `validation_error`
- `authentication_required`
- `invalid_credentials`
- `permission_denied`
- `resource_not_found`
- `resource_conflict`
- `invalid_state_transition`
- `dependency_unavailable`
- `rate_limit_exceeded`
- `internal_error`

### 6.3 Language negotiation

Supported languages: `es` and `en`.

Resolution order:
1. Authenticated user's saved preference.
2. Supported language from `Accept-Language`.
3. English (`en`) fallback.

The frontend may explicitly send `Accept-Language` on every request.

## 7. Initial user stories

### US-001 — Repository setup
As a developer, I want to clone the repository and run the application
locally so that I can contribute using a reproducible environment.

Acceptance:
- Setup instructions work on a clean environment.
- Configuration is provided through `.env.example`.
- Docker Compose starts PostgreSQL and Redis.
- Tests and quality checks can run locally.

### US-002 — API health
As an operator, I want to distinguish application health from
dependency readiness so that I can diagnose service availability.

Acceptance:
- `/api/v1/health` confirms that the API process is responding.
- `/api/v1/health/ready` verifies PostgreSQL and Redis.
- An unavailable dependency produces HTTP 503.

### US-003 — Localized API errors
As a frontend developer, I want stable error codes and localized
messages so that the interface can display errors consistently.

Acceptance:
- Error responses include `error.code`.
- The code does not change with the selected language.
- `Accept-Language: es` returns Spanish messages.
- `Accept-Language: en` returns English messages.
- Unsupported languages fall back to English.

### US-004 — User preferences
As a user, I want to select my language and theme so that I can use
the application comfortably.

Acceptance:
- Supported locales are `es` and `en`.
- Supported themes are `light`, `dark`, and `system`.
- Preferences persist for anonymous and authenticated users.

### US-005 — Secure AI assistance
As an organization member, I want an assistant to answer questions
using information I am authorized to access.

Acceptance:
- Retrieval respects organization and resource permissions.
- Answers include citations when applicable.
- Write actions require explicit confirmation.
- Approval decisions are never automated.
- Usage is subject to quotas and audit controls.

## 8. Out of scope for the initial MVP

- Subscription billing and payment processing.
- Microservices and Kubernetes.
- Advanced analytics beyond core operational metrics.
- Complex external integrations.
- High-availability infrastructure before the core application
  is verified.
- Autonomous AI approval decisions.
- Model fine-tuning and training custom foundation models.
- Complex multi-agent orchestration.

## 9. Definition of Done

A feature is complete when its implementation, relevant tests,
quality checks, documentation, and acceptance criteria have been
reviewed.

Database changes must include appropriate migrations.
Security-sensitive features must include negative authorization tests.
AI features must include permission, safety, and evaluation tests.
No feature is complete if it bypasses organization isolation.


## 10. Cross-cutting product requirements

### 10.1 Internationalization

The user interface must support:

- English (`en`).
- Spanish (`es`).

Requirements:

- A visible language selector must be available in the public interface.
- The initial language resolution order is:
  1. Saved user preference.
  2. Browser language, if supported.
  3. English as fallback.
- All user-facing strings must come from translation catalogs.
- Dates, numbers, and currencies must use locale-aware formatting.
- Emails and API error messages must respect the user's language.
- API errors must expose stable `error.code` values.
- The frontend will use `i18next` and `react-i18next`.

### 10.2 Theme preferences

The interface must support:

- `light`
- `dark`
- `system`

Requirements:

- The user can change the theme through a visible control.
- `system` follows the operating system color preference.
- The application must react to system theme changes.
- The selected theme must persist for anonymous visitors.
- Authenticated user preferences must synchronize with the backend.
- The initial page render should avoid a visible theme flash.

The frontend will use Tailwind CSS with class-based dark mode and CSS variables.

### 10.3 AI assistants

The MVP architecture must support the following assistants:

#### Workspace Assistant

- Answers natural-language questions about authorized organizational data.
- Uses retrieval-augmented generation (RAG).
- Provides references to the retrieved sources.

#### CRM Copilot

- Summarizes customer history.
- Suggests possible next actions.
- Drafts emails in English or Spanish.

#### Task Assistant

- Suggests subtasks and priorities.
- Summarizes task discussions.
- Can propose task creation, subject to user confirmation.

#### Approvals Assistant

- Summarizes approval requests.
- Highlights relevant information for human reviewers.
- Must never approve or reject a request autonomously.

### 10.4 AI security and governance

- Assistants operate with the permissions of the authenticated user.
- Retrieval must filter by organization and resource permissions.
- The LLM provider must be accessed through an internal gateway.
- Provider credentials must remain on the server.
- Write operations must be proposed and require explicit human confirmation.
- Tool arguments must be validated using explicit schemas.
- Retrieved content and user prompts are untrusted input.
- Usage, latency, token consumption, and estimated cost must be measurable.
- Organizations must be able to enable or disable AI assistants.
- Usage quotas must be enforceable per organization.

### 10.5 AI scope for the initial implementation

The initial architecture prepares for:

- LLM provider abstraction.
- Structured model outputs.
- Retrieval and citations.
- Tool calling.
- Human confirmation for write actions.
- Evaluation datasets and guardrails.

The following are not initial requirements:

- Training proprietary foundation models.
- Fine-tuning models.
- Autonomous approval decisions.
- Complex multi-agent orchestration.

## 11. Initial user experience requirements

The application must provide consistent:

- Loading states.
- Empty states.
- Error states.
- Success feedback.
- Responsive layouts.
- Accessible navigation and controls.

## 12. Stage 1 acceptance criteria

Stage 1 is complete when:

1. The repository has a documented and reproducible structure.
2. The backend uses `backend/app/`.
3. Python dependencies are locked and installable.
4. Ruff, pytest, and mypy are configured.
5. TypeScript checks and frontend builds run.
6. PostgreSQL and Redis start through Docker Compose.
7. SQLAlchemy sessions can connect to PostgreSQL.
8. Alembic can apply and report the initial migration.
9. The API exposes versioned health endpoints.
10. The readiness endpoint checks PostgreSQL and Redis.
11. API errors expose stable error codes.
12. `Accept-Language` supports English and Spanish error messages.
13. Automated tests pass.
14. No secrets or virtual environments are committed.
15. A developer can reproduce the environment using the README.
