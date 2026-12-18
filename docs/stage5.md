
# Stage 5 — Workflows, Approvals, and Audit

## 1. Objective and implementation status

Stage 5 introduces configurable business workflows, sequential approval
processing, immutable historical records, and organization-wide audit trails.

The implementation follows the existing modular-monolith architecture.

**Implementation status:** Code and migration specified.
Final verification remains pending until all database migrations,
automated tests, PostgreSQL concurrency checks, and static analysis
have been executed successfully.

## 2. Architecture

```text
FastAPI Router
      |
      v
Authentication
      |
      v
Active Organization Context
      |
      v
RBAC Authorization
      |
      v
Application Services
      |
      +---- WorkflowService
      |
      +---- ApprovalService
      |
      +---- AuditService
      |
      v
SQLAlchemy
      |
      v
PostgreSQL
```

Audit events are persisted in the same transaction as the
corresponding successful business operation.

## 3. Workflow definitions

### Workflow

Represents an editable workflow owned by an organization.

Supported statuses:

- DRAFT
- PUBLISHED
- ARCHIVED

Only DRAFT definitions can be modified.

### WorkflowVersion

Represents an immutable published snapshot.

Each publication receives a sequential version number
within its workflow.

Published versions are protected by PostgreSQL triggers
against UPDATE and DELETE.

Starting a revision changes the workflow lifecycle to DRAFT
without changing previously published versions.

### Workflow definition structure

```json
{
  "steps": [
    {
      "name": "Manager Review",
      "approver_user_id": "UUID",
      "condition": {
        "field": "amount",
        "operator": "gte",
        "value": 1000
      }
    },
    {
      "name": "Director Review",
      "approver_user_id": "UUID"
    }
  ]
}
```

Each step defines:

- Name.
- Assigned approver.
- Optional declarative condition.

The definition is validated before creation and publication.

## 4. Condition evaluation

Supported operators:

- eq
- ne
- in
- not_in
- gt
- gte
- lt
- lte
- exists

Conditions operate on top-level request payload fields.

No Python expression execution, eval, arbitrary SQL,
or dynamically supplied code is permitted.

When a condition evaluates to false, the corresponding
approval step is marked SKIPPED.

## 5. Approval requests

ApprovalRequest references a specific WorkflowVersion.

The request stores:

- Organization.
- Published workflow version.
- Requester.
- Title and description.
- Business payload.
- Current status.
- Current sequential step.
- Expiration.
- Completion or cancellation information.
- Optimistic concurrency version.

The request is never redirected to a newer workflow version.

### Approval statuses

- PENDING
- APPROVED
- REJECTED
- CANCELLED

APPROVED, REJECTED, and CANCELLED are terminal states.

Expired requests are transitioned to CANCELLED with
the reason `Expired`.

## 6. Approval steps and decisions

ApprovalStep represents an instantiated workflow step.

Each step contains:

- Request reference.
- Organization.
- Sequence index.
- Name.
- Assigned approver.
- Condition result.
- Current status.
- Activation and completion timestamps.

ApprovalDecision stores an individual decision.

Supported decisions:

- APPROVED
- REJECTED

Each decision contains:

- Organization.
- Request.
- Step.
- Actor.
- Result.
- Optional comment.
- Creation timestamp.

The database enforces uniqueness for the combination
of organization, step, and actor.

## 7. Sequential approval engine

Only the active PENDING step can receive a decision.

After APPROVED:

1. The current step is completed.
2. The next applicable step is activated.
3. The request remains PENDING.

After REJECTED:

1. The current step is marked REJECTED.
2. The request becomes REJECTED.
3. Remaining pending steps become SKIPPED.

When no applicable steps remain, the request becomes APPROVED.

The requester can cancel their own pending request.
Managers can cancel pending requests within their organization.

## 8. Authorization

Workflow operations use the existing RBAC system.

Relevant permissions:

- workflow:read
- workflow:create
- workflow:update
- workflow:publish
- approval:create
- approval:read
- approval:decide
- approval:cancel
- audit:read

A general approval permission does not grant permission
to decide every request.

The application additionally verifies that:

- The actor belongs to the active organization.
- The membership is ACTIVE.
- The actor is assigned to the current step.
- The request is PENDING.
- The step is currently active.

## 9. Multi-tenant integrity

All workflow and approval resources contain organization_id.

Composite foreign keys protect relationships involving:

- Workflow definitions.
- Published versions.
- Requesters.
- Approval requests.
- Approval steps.
- Approvers.
- Individual decisions.
- Audit actors.

Every service query includes the active organization.

Foreign resources are returned as not found where appropriate
to avoid disclosing their existence.

## 10. Concurrency and transactions

ApprovalRequest uses SQLAlchemy version_id_col.

Decision operations use SELECT FOR UPDATE in PostgreSQL.

The following changes are committed atomically:

- ApprovalDecision insertion.
- ApprovalStep transition.
- ApprovalRequest transition.
- AuditEvent insertion.

Stale updates produce HTTP 409.

Unique constraints provide an additional defense against
duplicate decisions.

SQLite is used for fast API tests, but it does not provide
the same row-locking guarantees as PostgreSQL.

## 11. Audit model

AuditEvent stores:

- Actor.
- Organization.
- Action.
- Resource type.
- Resource identifier.
- Outcome.
- Sanitized metadata.
- Correlation identifier.
- Creation timestamp.

Relevant operations include:

- Workflow creation and modification.
- Workflow publication and archiving.
- Approval creation.
- Approval decisions.
- Approval cancellation and expiration.
- Task creation and modification.
- Task assignment and state transitions.
- Task comment modifications.
- Membership status changes.
- Membership role changes.

Passwords, authentication tokens, secrets, and credentials
must never be stored in audit metadata.

### Immutability

PostgreSQL triggers prevent UPDATE and DELETE operations on:

- workflow_versions
- approval_decisions
- audit_events

The audit API exposes read-only operations.

## 12. Audit queries

The audit endpoint supports:

- actor_user_id
- resource_type
- resource_id
- action
- outcome
- date_from
- date_to
- page
- page_size

Every query is restricted to the active organization.

## 13. Database migration

Migration revision:

`b7e5c8a2d941`

Expected predecessor:

`a52b6c2ec2fd`

New tables:

- workflows
- workflow_versions
- approval_requests
- approval_steps
- approval_decisions
- audit_events

PostgreSQL triggers protect historical records.

## 14. API endpoints

### Workflows

| Method | Endpoint |
|---|---|
| POST | /workflows |
| GET | /workflows |
| GET | /workflows/{id} |
| PATCH | /workflows/{id} |
| POST | /workflows/{id}/publish |
| POST | /workflows/{id}/revisions |
| GET | /workflows/{id}/versions |
| GET | /workflow-versions/{id} |
| POST | /workflows/{id}/archive |

### Approvals

| Method | Endpoint |
|---|---|
| POST | /approvals |
| GET | /approvals |
| GET | /approvals/{id} |
| POST | /approvals/{id}/decision |
| POST | /approvals/{id}/cancel |

### Audit

| Method | Endpoint |
|---|---|
| GET | /audit/events |

All endpoints are under `/api/v1`.

## 15. Testing

API tests:

- Workflow creation.
- Workflow publication.
- Immutable versions.
- Workflow revisions.
- Approval creation.
- Sequential decisions.
- Rejection.
- Duplicate decisions.
- Assigned approver validation.
- Conditions.
- Expiration.
- Cancellation.
- Tenant isolation.
- Audit filtering and isolation.

Unit tests:

- Condition evaluation.
- Numeric comparisons.
- Equality.
- Membership operators.
- Missing fields.
- Boolean/numeric type separation.

Integration tests:

- Optimistic approval concurrency.
- PostgreSQL immutable audit records.
- PostgreSQL immutable workflow versions.

PostgreSQL-specific checks must be executed against a real
PostgreSQL instance.

## 16. Verification commands

From backend/:

```bash
uv run alembic heads
uv run alembic upgrade head
uv run python -m app.modules.authorization.seed_cli
uv run alembic current

uv run pytest tests/unit/test_workflow_conditions.py -v

uv run pytest tests/api/test_workflows.py -v
uv run pytest tests/api/test_approvals.py -v
uv run pytest tests/api/test_audit.py -v

uv run pytest tests/integration/test_approval_concurrency.py -v
uv run pytest tests/integration/test_audit_immutability.py -v

uv run pytest -v

uv run ruff check .
uv run ruff format --check .
uv run mypy app
```

## 17. Definition of Done

- [x] Workflow ORM models specified.
- [x] Approval ORM models specified.
- [x] Audit ORM model specified.
- [x] Workflow schemas implemented.
- [x] Declarative condition evaluator implemented.
- [x] Workflow service implemented.
- [x] Approval decision engine implemented.
- [x] Audit service and filters implemented.
- [x] REST routers implemented.
- [x] RBAC integration specified.
- [x] Alembic migration specified.
- [x] Task and membership audit integration specified.
- [x] API and security tests specified.
- [x] Documentation updated.

Pending runtime verification:

- [ ] Migration successfully applied to PostgreSQL.
- [ ] Permission seed executed successfully.
- [ ] All workflow API tests passing.
- [ ] All approval API tests passing.
- [ ] All audit API tests passing.
- [ ] All unit tests passing.
- [ ] PostgreSQL concurrency tests passing.
- [ ] Immutable-record trigger tests passing.
- [ ] Cross-organization tests passing.
- [ ] Ruff checks passing.
- [ ] Mypy checks passing.
- [ ] Full backend test suite passing.

**Closure rule:** Stage 5 is considered closed only after
all runtime verification requirements have been completed.
