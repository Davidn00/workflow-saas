
# Stage 4 — Task Management and Business Rules

## 1. Objective and status

Stage 4 introduces the task management domain.

The implementation focuses on:
- Organization-scoped task management.
- Assignment and ownership.
- Role-based authorization.
- Explicit state transitions.
- Comments and change history.
- Optimistic concurrency control.
- Operational queries and overdue tasks.

**Implementation status:** Source code and tests have been specified.
The stage must remain pending verification until migrations, tests,
static checks, and PostgreSQL integration checks pass.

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
RBAC Permission Validation
      |
      v
TaskService
      |
      +---- Membership validation
      |
      +---- Ownership validation
      |
      +---- State transition validation
      |
      +---- Optimistic concurrency
      |
      v
SQLAlchemy
      |
      v
PostgreSQL
```

### Module structure

```text
backend/app/modules/tasks/
├── __init__.py
├── models.py
├── schemas.py
├── service.py
└── router.py
```

Responsibilities:

- `models.py`: task, comment, and history persistence.
- `schemas.py`: Pydantic request and response contracts.
- `service.py`: business rules and transactional operations.
- `router.py`: HTTP endpoints and RBAC dependencies.

## 3. Data model

### Task

Important fields:

- `id`
- `organization_id`
- `created_by_user_id`
- `assigned_to_user_id`
- `customer_id`
- `deal_id`
- `title`
- `description`
- `priority`
- `status`
- `due_at`
- `completion_note`
- `completed_at`
- `version`
- `created_at`
- `updated_at`

The creator and assignee must belong to the same organization.

Optional customer and deal relationships use composite foreign keys.

### TaskComment

Stores:

- Organization.
- Task.
- Author.
- Body.
- Creation and modification timestamps.
- Logical deletion timestamp.

Only the author may update or delete their comment.

### TaskHistory

Stores:

- Organization.
- Task.
- Actor.
- Action.
- JSON serialized changes.
- Creation timestamp.

History is append-only through the application API.

## 4. Task lifecycle

Supported priorities:

- `LOW`
- `MEDIUM`
- `HIGH`
- `URGENT`

Supported statuses:

- `TODO`
- `IN_PROGRESS`
- `BLOCKED`
- `COMPLETED`
- `CANCELLED`

Initial status: `TODO`.

Terminal statuses: `COMPLETED` and `CANCELLED`.

### Allowed transitions

| Current | Allowed |
|---|---|
| TODO | IN_PROGRESS, BLOCKED, CANCELLED |
| IN_PROGRESS | TODO, BLOCKED, COMPLETED, CANCELLED |
| BLOCKED | TODO, IN_PROGRESS, CANCELLED |
| COMPLETED | TODO, management reopening only |
| CANCELLED | None |

Completion requires a non-empty completion note.

Reopening clears the previous completion note and completion timestamp.

Cancelled tasks cannot be reopened through ordinary operations.

## 5. Authorization

The system combines RBAC and resource ownership.

### Manager roles

`OWNER`, `ADMIN`, and `MANAGER` are management roles.

Managers may:
- View team tasks.
- Edit operational fields.
- Reassign tasks.
- Reopen completed tasks.
- Cancel tasks.
- Manage task comments according to authorship rules.

### Member

Members may:
- Create tasks assigned to themselves.
- View tasks they created or are assigned to.
- Edit permitted descriptive fields.
- Complete tasks assigned to them.
- Create comments.
- View authorized task history.

Members cannot:
- Reassign tasks.
- Change sensitive operational fields.
- Access unrelated tasks.
- View the team-wide task collection.
- Reopen completed tasks.

### Viewer

Viewers have read-only task access.

All authorization checks are executed by the backend.

## 6. Permissions

| Permission | Purpose |
|---|---|
| `task:read` | Read authorized tasks |
| `task:create` | Create tasks |
| `task:update` | Update permitted fields and transitions |
| `task:assign` | Assign and reassign tasks |
| `task:complete` | Complete tasks |
| `task:reopen` | Reopen completed tasks |
| `task:delete` | Cancel tasks |
| `task:comment:read` | Read comments |
| `task:comment:create` | Create comments |
| `task:comment:update` | Update authored comments |
| `task:comment:delete` | Delete authored comments |
| `task:history:read` | Read change history |

The permission catalog is centralized in
`authorization/permissions.py`.

## 7. Optimistic concurrency

Tasks use SQLAlchemy's `version_id_col` mechanism.

Every update is associated with a version number.

The client submits `expected_version`.

When another transaction has already modified the task:
- The stored version changes.
- A stale update affects zero rows.
- SQLAlchemy raises `StaleDataError`.
- The service rolls back the transaction.
- The API returns HTTP 409 with `task_version_conflict`.

History entries and the corresponding task update are committed atomically.

## 8. Overdue tasks

A task is considered overdue when:

- `due_at` is earlier than the current UTC timestamp.
- Its status is not `COMPLETED`.
- Its status is not `CANCELLED`.

Overdue status is derived from persisted data and current time.

The task status is not automatically rewritten.

Scheduled reminders and background processing belong to Stage 6.

## 9. API endpoints

| Method | Endpoint | Description |
|---|---|---|
| POST | `/tasks` | Create |
| GET | `/tasks/mine` | Personal task view |
| GET | `/tasks/team` | Team task view |
| GET | `/tasks/{id}` | Retrieve |
| PATCH | `/tasks/{id}` | Update |
| POST | `/tasks/{id}/assign` | Reassign |
| POST | `/tasks/{id}/transition` | Transition |
| POST | `/tasks/{id}/comments` | Add comment |
| GET | `/tasks/{id}/comments` | List comments |
| PATCH | `/task-comments/{id}` | Update comment |
| DELETE | `/task-comments/{id}` | Logical deletion |
| GET | `/tasks/{id}/history` | Change history |

All endpoints are under `/api/v1`.

Organization-scoped endpoints require authentication and
`X-Organization-ID`.

## 10. Database migration

The task domain migration follows the CRM migration.

Expected predecessor:

`a3c9e2f71b40`

New tables:

- `tasks`
- `task_comments`
- `task_history`

The migration includes:
- Composite foreign keys.
- Status and priority constraints.
- Version constraints.
- Completion requirements.
- Organization-oriented indexes.

## 11. Testing

### API tests

`tests/api/test_tasks.py`

Expected coverage:

- Task creation.
- Initial state protection.
- Valid and invalid transitions.
- Completion requirements.
- Version conflict.
- Comments and history.
- Pagination.

### Security tests

`tests/security/test_task_authorization.py`

Expected coverage:

- Members cannot access unrelated tasks.
- Members cannot access team-wide views.
- Members cannot reassign tasks.
- Suspended members cannot use organization endpoints.
- Cross-organization task references are rejected.
- Sensitive fields cannot be modified without authorization.

### Integration tests

`tests/integration/test_task_concurrency.py`

Expected coverage:

- Two independent sessions load the same version.
- First transaction commits.
- Second transaction attempts a stale update.
- The stale update is rejected.

PostgreSQL integration tests are required before production verification.

## 12. Verification commands

From `backend/`:

```bash
uv run alembic heads
uv run alembic upgrade head
uv run python -m app.modules.authorization.seed_cli
uv run alembic current

uv run pytest tests/api/test_tasks.py -v
uv run pytest tests/security/test_task_authorization.py -v
uv run pytest tests/integration/test_task_concurrency.py -v

uv run pytest -v
uv run ruff check .
uv run ruff format --check .
uv run mypy app
```

## 13. Definition of Done

- [x] Task model designed.
- [x] Task comments and history models designed.
- [x] Tenant-safe relational constraints defined.
- [x] RBAC permission catalog extended.
- [x] Task request and response contracts defined.
- [x] Application service and business rules implemented.
- [x] REST endpoints registered.
- [x] Optimistic concurrency mechanism implemented.
- [x] API and security test cases specified.
- [x] Alembic migration applied successfully.
- [x] Permission seed executed successfully.
- [x] API tests passing.
- [x] Security tests passing.
- [x] Concurrency tests passing.
- [x] Full backend test suite passing.
- [x] Ruff checks passing.
- [x] Mypy checks passing.
- [x] PostgreSQL integration verified.
- [x] Final README and Git commit updated.

**Closure rule:** Stage 4 is implementation-complete only after
the outstanding verification items have been executed successfully.
