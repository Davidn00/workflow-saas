# Stage 6 — Asynchronous Processing and Integrations

## 1. Objective

Stage 6 introduces reliable asynchronous execution and external integrations.

Long-running operations must execute independently from FastAPI HTTP request processing.

The system uses PostgreSQL as the source of truth, Redis as the message broker, and Celery as the task execution framework.

**Implementation status:** Implementation specified. Final closure requires successful migration, automated tests, PostgreSQL concurrency verification, SMTP integration testing, and worker recovery testing.

## 2. Architecture

```text
FastAPI
   |
   v
Application Services
   |
   +--------------------+
   |                    |
   v                    v
PostgreSQL           Redis
   |                    |
   |                    v
   |                 Celery
   |                    |
   |       +------------+------------+
   |       |            |            |
   |       v            v            v
   |    General      Notifications  Exports
   |    Worker       Worker         Worker
   |       |
   |       v
   |    Outbox
   |
   +---- Celery Beat
   |
   +---- AI Worker (isolated queue)
```

PostgreSQL is authoritative for job states, outbox events, notification delivery records, and export metadata.

Redis is an infrastructure component and must not be the sole persistence mechanism for business operations.

## 3. Background jobs

BackgroundJob records:

- Job identifier.
- Organization.
- Initiating user.
- Job type.
- Idempotency key.
- Validated payload.
- Execution status.
- Attempts and maximum attempts.
- Result.
- Error code and sanitized error message.
- Creation, start, and completion timestamps.

Supported states:

- QUEUED
- RUNNING
- SUCCEEDED
- FAILED
- CANCELLED

The application must not accept arbitrary task names, Python imports, or executable expressions from HTTP requests.

## 4. Celery queues

| Queue | Responsibility |
|---|---|
| default | General background operations |
| notifications | Transactional email |
| exports | CSV and XLSX generation |
| outbox | Event publication |
| reminders | Scheduled reminders |
| ai | Future embedding indexing |

AI processing has independent worker capacity and cannot consume general worker concurrency.

## 5. Execution reliability

Celery configuration includes:

- Late acknowledgement.
- Worker-loss rejection.
- Prefetch multiplier of one.
- JSON-only serialization.
- Soft and hard timeouts.
- Exponential retry backoff.
- Separate execution concurrency.
- Result expiration.

PostgreSQL stores durable job state.

Worker recovery must distinguish active jobs from abandoned jobs by using execution leases or heartbeats.

## 6. Transactional outbox

OutboxEvent stores:

- Event ID.
- Organization.
- Event type.
- Deduplication key.
- JSON payload.
- Publication status.
- Attempts.
- Next retry timestamp.
- Publication timestamp.
- Last sanitized error.

The business operation and its corresponding event must be committed in the same PostgreSQL transaction.

A separate worker publishes pending events to Celery.

PostgreSQL row locking with SKIP LOCKED prevents concurrent publishers from claiming the same pending event simultaneously.

## 7. Delivery guarantees and idempotency

The architecture provides at-least-once message delivery.

It does not promise exactly-once execution across PostgreSQL, Redis, and external SMTP providers.

Consumers must:

1. Receive a stable event identifier.
2. Check whether the event has already been processed.
3. Execute the operation.
4. Persist the business result and processed-event marker atomically whenever the operation is database-only.

External side effects require stable identifiers, delivery tracking, and explicit retry policies.

SMTP may deliver a duplicate if the provider accepts a message but the worker crashes before recording success.

## 8. Notifications

Email delivery uses SMTP with TLS and environment-managed credentials.

Supported purposes:

- Email verification.
- Password recovery.
- Organization invitations.
- Task assignment.
- Task due-date reminders.
- Approval decisions.

Templates are localized using the recipient's persisted language preference.

Supported locales:

- Spanish (`es`).
- English (`en`).

Sensitive tokens are encrypted before persistence and decrypted only by authorized delivery workers.

Plaintext credentials, authentication tokens, and email secrets must never be included in logs.

## 9. Notification tracking

EmailDelivery records:

- Recipient.
- User and organization.
- Purpose.
- Locale.
- Subject.
- Idempotency key.
- Delivery status.
- Attempt count.
- Provider message identifier.
- Sanitized failure information.
- Creation and sending timestamps.

Supported states:

- QUEUED
- SENDING
- SENT
- FAILED

## 10. Exports

Export operations run independently of FastAPI.

Supported formats:

- CSV
- XLSX

Each export is associated with a persistent background job.

Export files:

- Are generated in private storage.
- Have server-generated filenames.
- Are restricted to the owning organization.
- Are accessible only through authorized endpoints.
- Have configurable expiration.
- Are removed by periodic cleanup.

Filesystem paths are never accepted from clients or exposed in API responses.

## 11. Scheduled tasks

Celery Beat schedules:

- Outbox publication.
- Upcoming task deadline reminders.
- Expired export cleanup.
- Abandoned job recovery.

Reminder deduplication keys include task identity, due date, and reminder interval.

A task must not receive the same logical reminder more than once.

## 12. Security

- All tenant-owned records retain organization isolation.
- Workers validate organization ownership.
- Job parameters are validated before execution.
- SMTP credentials remain outside the repository.
- Email tokens are encrypted at rest.
- Export paths are resolved and validated.
- Download endpoints require authorization.
- Logs exclude secrets and sensitive payloads.
- AI workers use independent queue capacity.

## 13. Testing

Required verification:

- Background job lifecycle.
- Idempotent job creation.
- Duplicate Outbox events.
- Concurrent event publishers.
- Worker retry and recovery.
- Spanish and English email rendering.
- Email token encryption.
- SMTP failure handling.
- Invitation delivery.
- Password recovery delivery.
- Task assignment notifications.
- Approval notifications.
- Reminder deduplication.
- CSV and XLSX exports.
- Tenant isolation.
- Export authorization.
- Expired file cleanup.

PostgreSQL integration tests must validate row locking and concurrent execution.

## 14. API endpoints

| Method | Endpoint | Purpose |
|---|---|---|
| GET | /api/v1/jobs | List authorized jobs |
| GET | /api/v1/jobs/{job_id} | Inspect job status |
| POST | /api/v1/exports/tasks | Schedule task export |
| GET | /api/v1/exports/{export_id}/download | Download export |

## 15. Definition of Done

- [x] Celery application configuration specified.
- [x] Independent worker queues defined.
- [x] Persistent job model specified.
- [x] Outbox event model specified.
- [x] Consumer idempotency model specified.
- [x] Email delivery model specified.
- [x] SMTP adapter specified.
- [x] Localized email templates introduced.
- [x] Export model and service specified.
- [x] Scheduled reminder logic introduced.
- [x] API contracts specified.
- [x] Docker worker services specified.
- [x] Documentation updated.

Runtime verification:

- [x] Alembic migration applied successfully.
- [x] PostgreSQL integration tests passing.
- [x] Full test suite passing.
- [x] Ruff checks passing.
- [x] Mypy checks passing.
- [x] Celery workers starting successfully.
- [x] Celery Beat starting successfully.
- [x] Redis outage recovery verified.
- [x] SMTP delivery verified.
- [x] Email failure handling verified.
- [x] Outbox retry and recovery verified.
- [x] Export generation verified.
- [x] Export authorization verified.
- [x] Temporary file expiration verified.
- [x] Tenant isolation verified.
- [x] Worker recovery verified.

**Closure rule:** Stage 6 is considered complete only after all runtime verification requirements have passed.