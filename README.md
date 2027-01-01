# WorkFlow SaaS

Multi-tenant business operations platform for customer relationship management, task coordination, and approval workflows.

[![Deploy to AWS](https://github.com/Davidn00/workflow-saas/actions/workflows/deploy.yml/badge.svg)](https://github.com/Davidn00/workflow-saas/actions/workflows/deploy.yml)
[![Repository](https://img.shields.io/badge/GitHub-Davidn00%2Fworkflow--saas-181717?logo=github)](https://github.com/Davidn00/workflow-saas)

**Live demo:** https://workflow-saas.duckdns.org/login  
**Repository:** https://github.com/Davidn00/workflow-saas

> Portfolio project demonstrating Python backend engineering, secure multi-tenancy, relational integrity, REST API design, asynchronous processing, React/TypeScript integration, automated quality checks, and AWS deployment.

## Product overview

WorkFlow SaaS provides small businesses with a shared workspace to manage:

- Users, organizations, memberships, invitations, roles, and permissions.
- Customers, contacts, internal notes, and commercial opportunities.
- Tasks, assignments, comments, deadlines, and operational history.
- Configurable workflows, sequential approvals, and audit events.
- Background jobs, transactional outbox processing, notifications, and exports.
- Spanish/English interface localization and light/dark/system themes.

The application follows a **modular monolith** architecture. FastAPI routers define HTTP contracts, application services enforce business rules, and PostgreSQL remains the source of truth.

### Current implementation status

The core business platform (identity, organizations, RBAC, CRM, tasks, workflows, approvals, audit, jobs, and exports) is implemented in the repository and deployed.

The AI work in Stage 8 is **partially implemented**: the repository contains LLM abstractions, RAG/indexing services, agent/tool foundations, evaluation tests, and a React assistant interface. However, the backend API router does not currently register assistant endpoints, indexing is not triggered automatically by business-resource changes, and uploaded-document ingestion is not implemented. The assistant UI therefore must not be represented as a fully operational end-to-end production feature yet. See [`docs/stage8.md`](docs/stage8.md).

The production configuration included with the project archive selects `AI_PROVIDER=mock` and `EMAIL_ENABLED=false`. This is a controlled demo configuration: it does not represent a live external LLM provider or active SMTP delivery.

## Architecture

```text
Browser
  |
  | HTTPS
  v
Caddy reverse proxy
  |                         |
  | /api/*, /docs,           | all other paths
  | /redoc, /openapi.json    |
  v                         v
FastAPI API                Nginx static frontend
  |
  +-- Identity and sessions
  +-- Organizations and memberships
  +-- Authorization / RBAC
  +-- CRM
  +-- Tasks
  +-- Workflows and approvals
  +-- Audit
  +-- Jobs and exports
  |
  +-------------------- PostgreSQL 16 + pgvector
  |
  +-------------------- Redis 7
                             |
                             +-- Celery worker
                             +-- AI worker (foundation)
                             +-- Celery Beat
```

### Multi-tenancy and authorization

- The application uses a shared PostgreSQL database and schema.
- Organization-owned records carry an `organization_id`.
- Protected organization-scoped requests use a bearer token and `X-Organization-ID`.
- The active organization is validated against the authenticated user's active membership.
- RBAC permissions are checked server-side.
- Composite foreign keys and organization-scoped queries protect tenant relationships.
- User-supplied resource IDs never replace server-side authorization checks.

### Production topology

The deployed topology uses one AWS EC2 instance running Docker Compose:

- Caddy terminates HTTPS and routes requests.
- Nginx serves the compiled React application.
- FastAPI serves the REST API.
- PostgreSQL with pgvector stores application data.
- Redis supports Celery queues and results.
- Separate Celery processes handle general work, AI indexing foundations, and scheduled tasks.

PostgreSQL and Redis are self-hosted on the EC2 instance; the current deployment does not use RDS, ElastiCache, ECS, EKS, an Application Load Balancer, or a NAT Gateway.

## Technology stack

### Backend

- Python 3.12+
- FastAPI and Pydantic v2
- SQLAlchemy 2.x and Alembic
- PostgreSQL 16 with pgvector
- Redis 7 and Celery
- PyJWT and Argon2 password hashing (`pwdlib`)
- HTTPX, Jinja2, OpenPyXL
- Pytest, Ruff, mypy, pip-audit, pytest-cov
- `uv` for dependency and lockfile management

### Frontend

- React and TypeScript
- Vite
- Tailwind CSS 4
- React Router
- TanStack Query
- Axios
- React Hook Form and Zod
- i18next / react-i18next
- Base UI and reusable shadcn-style components
- Oxlint and Vitest / React Testing Library

### Infrastructure and delivery

- Docker and Docker Compose
- AWS EC2, IAM, Systems Manager (SSM), and EBS
- Terraform
- GitHub Actions
- GitHub Container Registry (GHCR)
- GitHub OIDC federation to AWS
- Caddy for automatic HTTPS

## Implemented capabilities

### Identity, organizations, and security

- User registration, login, access tokens, and rotating refresh sessions.
- Password recovery and email verification token lifecycle.
- Argon2id password hashing.
- Organization creation, membership management, and invitations.
- Built-in roles and granular permissions.
- Persistent locale and theme preferences.
- Active organization context and server-side authorization.

### CRM and commercial pipeline

- Customer creation, retrieval, update, and logical archive.
- Organization-scoped duplicate prevention.
- Customer contacts and internal notes.
- Commercial deals and pipeline transitions.
- Filtering, pagination, and allowlisted sorting.
- Currency-aware opportunity metrics.
- Bounded CSV exports with spreadsheet-formula neutralization.

### Tasks

- Organization-scoped tasks and active-member assignments.
- Priorities, due dates, status transitions, and completion requirements.
- Customer and opportunity relationships.
- Comments and append-only history.
- Manager/member authorization rules.
- Optimistic concurrency to prevent lost updates.
- Personal and team views, filters, and overdue detection.

### Workflows, approvals, and audit

- Configurable organization-scoped workflow definitions.
- Safe declarative conditions.
- Immutable published workflow versions.
- Approval requests instantiated from published snapshots.
- Sequential approval decisions and expiration/cancellation.
- Transactional decision handling and concurrency protection.
- Append-only audit events and sanitized metadata.
- PostgreSQL protections for historical records.

### Asynchronous processing and exports

- Celery workers separated from the HTTP process.
- Redis broker and result backend.
- Persistent background-job tracking.
- Transactional outbox and idempotent event consumers.
- Localized email templates (Spanish and English).
- SMTP integration configurable through environment variables.
- Background CSV/XLSX exports and temporary private storage.
- Scheduled task reminders and expired-export cleanup.

### Frontend experience

- Authentication and organization selection.
- Permission-aware navigation.
- Dashboard, CRM, tasks, approvals, members, and audit screens.
- Spanish and English localization.
- Light, dark, and system themes.
- Responsive layouts and consistent loading/error/empty states.

### AI foundation — partial

- Provider abstraction with Ollama and deterministic mock clients.
- Versioned Spanish and English prompts.
- PostgreSQL/pgvector knowledge models and retrieval/indexing services.
- Celery indexing task and AI worker queue.
- RAG chunking, embeddings, hybrid retrieval, and citation components.
- Agent tool registry, bounded execution foundations, and action-proposal models.
- Deterministic tests for RAG preprocessing, citations, prompt injection, tenant isolation, and proposal safety.

**Not complete end-to-end:** assistant HTTP endpoints are not registered in `backend/app/api/v1/router.py`; the frontend assistant client calls endpoints that the backend does not currently expose. Automatic indexing hooks for CRM/task changes and private document ingestion are also pending. The public demo configuration uses the mock provider.

## Repository structure

```text
workflow-saas/
├── .github/
│   └── workflows/
│       ├── ci.yml
│       └── deploy.yml
├── backend/
│   ├── app/
│   │   ├── api/v1/
│   │   ├── core/
│   │   ├── db/
│   │   ├── modules/
│   │   │   ├── assistants/
│   │   │   ├── audit/
│   │   │   ├── authorization/
│   │   │   ├── crm/
│   │   │   ├── exports/
│   │   │   ├── identity/
│   │   │   ├── jobs/
│   │   │   ├── notifications/
│   │   │   ├── organizations/
│   │   │   ├── outbox/
│   │   │   ├── preferences/
│   │   │   ├── tasks/
│   │   │   └── workflows/
│   │   ├── shared/
│   │   └── workers/
│   ├── migrations/versions/
│   ├── tests/
│   │   ├── api/
│   │   ├── evals/
│   │   ├── integration/
│   │   ├── security/
│   │   └── unit/
│   ├── pyproject.toml
│   └── uv.lock
├── frontend/
│   ├── e2e/                 # Playwright placeholders; not active yet
│   ├── public/
│   ├── scripts/
│   ├── src/
│   │   ├── app/
│   │   ├── components/
│   │   ├── features/
│   │   ├── hooks/
│   │   ├── i18n/
│   │   ├── lib/
│   │   ├── providers/
│   │   └── types/
│   ├── package.json
│   └── package-lock.json
├── deploy/
│   └── deploy.sh
├── docs/
│   ├── adr/
│   ├── ai/
│   ├── architecture/
│   ├── security/
│   ├── stage1.md ... stage9.md
│   └── ...
├── infra/aws/
│   ├── main.tf
│   ├── github_oidc.tf
│   ├── variables.tf
│   ├── outputs.tf
│   └── user_data.sh
├── Caddyfile
├── docker-compose.yml
├── docker-compose.production.yml
├── .env.example
├── .env.production.example
├── CONTRIBUTING.md
├── README.md
└── WorkFlow_SaaS_Documentacion.docx
```

## Local development

### Prerequisites

- Git
- Python 3.12+
- `uv`
- Node.js 22+ and npm 10+
- Docker Desktop / Docker Engine with Compose plugin

### 1. Clone and configure

```bash
git clone https://github.com/Davidn00/workflow-saas.git
cd workflow-saas
cp .env.example .env
```

Edit `.env` and provide local-only values for PostgreSQL, `JWT_SECRET_KEY`, and `EMAIL_TOKEN_ENCRYPTION_KEY`. Never reuse production secrets.

For deterministic development without local model inference, set:

```dotenv
AI_PROVIDER=mock
```

### 2. Start PostgreSQL and Redis

```bash
docker compose up -d postgres redis
docker compose ps
```

The PostgreSQL image includes pgvector. Redis is exposed only on the local loopback interface by the development Compose file.

### 3. Install and initialize the backend

```bash
cd backend
uv sync --locked
uv run alembic upgrade head
uv run python -m app.modules.authorization.seed_cli
```

Run the API:

```bash
uv run uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

In separate terminals, run the background workers when needed:

```bash
uv run celery -A app.workers.celery_app:celery_app worker \
  --loglevel=INFO \
  --queues=default,notifications,outbox,reminders,exports
```

```bash
uv run celery -A app.workers.celery_app:celery_app worker \
  --loglevel=INFO \
  --queues=ai
```

```bash
uv run celery -A app.workers.celery_app:celery_app beat --loglevel=INFO
```

### 4. Start the frontend

In a new terminal:

```bash
cd frontend
cp .env.example .env.local
npm ci
npm run dev
```

Local URLs:

| Service | URL |
|---|---|
| Frontend | http://localhost:5173 |
| API | http://localhost:8000 |
| Swagger UI | http://localhost:8000/docs |
| ReDoc | http://localhost:8000/redoc |
| OpenAPI | http://localhost:8000/openapi.json |

## API conventions

- All application routes are versioned under `/api/v1`.
- Protected routes use bearer authentication.
- Organization-scoped routes require `X-Organization-ID`.
- Pagination uses `page` and `page_size` with bounded page sizes.
- Sorting fields are allowlisted by endpoint.
- Errors use stable application error codes and localized messages.

The registered API route groups currently cover health, identity/users, preferences, organizations, CRM, tasks, workflows, approvals, audit, jobs, and exports. Assistant routes are not yet registered.

## Testing and code quality

Run the backend checks from `backend/`:

```bash
uv run ruff check .
uv run ruff format --check .
uv run mypy app
uv run pytest -q --cov=app --cov-report=term-missing
uv run pip-audit
```

The backend suite is organized into API, unit, integration, security, and deterministic AI-evaluation tests. Integration tests use PostgreSQL/pgvector and Redis; start those services before running the full suite.

Run frontend checks from `frontend/`:

```bash
npm ci
npm run lint
npm run typecheck
npm run test
npm run i18n:check
npm audit --audit-level=high
npm run build
```

**End-to-end status:** Playwright configuration and spec files in the supplied archive are empty placeholders. E2E tests are not part of the current CI pipeline and must not be reported as passing.

## CI/CD and AWS deployment

The repository contains two GitHub Actions workflows:

- [`ci.yml`](.github/workflows/ci.yml): backend and frontend quality gates, database-backed backend tests, dependency audits, Trivy filesystem scan, and build validation.
- [`deploy.yml`](.github/workflows/deploy.yml): on pushes to `main`, calls CI, builds and pushes backend/frontend images to GHCR using the commit SHA, then deploys to AWS.

### Automated deployment flow

1. A push to `main` or manual `workflow_dispatch` starts `deploy.yml`.
2. The reusable CI workflow runs backend, frontend, and security jobs.
3. Only after CI succeeds, Docker images are built and published to GHCR with `${GITHUB_SHA}` tags.
4. GitHub Actions requests a short-lived AWS role session through OIDC.
5. AWS Systems Manager sends the deployment command to the EC2 instance; no SSH key or permanent AWS access key is stored in GitHub.
6. The instance runs `deploy/deploy.sh`, which validates Compose configuration, pulls the new images, creates a PostgreSQL dump, applies migrations and RBAC seed, activates the new containers, checks HTTPS endpoints, and rolls back the application image/configuration if health checks fail.

The production workflow uses the GitHub environment named `production` and serializes deployments so a second deployment cannot interrupt one already in progress.

### GitHub environment variables

Configure these **variables** in the repository's `production` environment:

| Variable | Purpose |
|---|---|
| `AWS_ROLE_ARN` | ARN of the IAM role output by Terraform (`github_deploy_role_arn`). |
| `AWS_REGION` | Region containing the EC2 instance and SSM command target. |
| `EC2_INSTANCE_ID` | Target EC2 instance ID. |

The workflow uses the automatically provided `GITHUB_TOKEN` to publish images to GHCR. It does not require permanent AWS access-key secrets.

Restrict the `production` environment to `main`. Add required reviewers if manual approval is desired and supported by the repository plan. The IAM trust policy must match the repository's actual GitHub OIDC `sub` format (immutable owner/repository IDs for newer repositories, or the classic owner/repository format).

### Production infrastructure

The deployed configuration is defined under `infra/aws/` and uses:

- Ubuntu 24.04 LTS on a single EC2 instance.
- `c7i-flex.large` (2 vCPU / 4 GiB RAM) in the configured AWS region.
- Encrypted 30 GiB gp3 root EBS volume.
- Security group ingress limited to TCP 80 and 443.
- Instance profile with `AmazonSSMManagedInstanceCore`; SSH ingress is not opened.
- Caddy for automatic HTTPS on `workflow-saas.duckdns.org`.
- Docker Compose services: `postgres`, `redis`, `db-init`, `api`, `worker`, `ai-worker`, `beat`, `frontend`, and `caddy`.

This is a single-instance demo topology, not a highly available production architecture. PostgreSQL and Redis are self-managed on the EC2 host.

### Operational notes

- `db-init` applies Alembic migrations and seeds built-in RBAC roles before API/workers start.
- `deploy.sh` keeps the previous application image/configuration for rollback and retains up to seven recent database dump files on the host.
- Application rollback does not automatically reverse database migrations. Use backward-compatible expand/contract migrations and rehearse database restore separately.
- Docker named volumes and backup files reside on the EC2 host. The Terraform root volume is configured to be deleted on instance termination; do not replace/destroy the instance without a verified external backup.
- The current topology does not configure managed PostgreSQL, managed Redis, multi-AZ failover, autoscaling, or a CloudWatch alarm/agent stack.
- The archive's Terraform state snapshot and Terraform configuration show a region inconsistency. Before any future `terraform apply`, refresh and verify the real region, `terraform output region`, the GitHub `AWS_REGION` variable, and the EC2/KMS resource region. Do not use a stale local state snapshot as the authority.

### Cost warning

The EC2 instance is not assumed to be covered by a permanent free tier. On-demand compute alone for `c7i-flex.large` is roughly USD 62/month at the published us-east-1 reference rate for 730 hours, before EBS, public IPv4, outbound transfer, taxes, and any other AWS charges. Actual pricing depends on region and account. Review the AWS Pricing Calculator and Billing before leaving the instance running.

## Security notes

- Do not commit `.env`, `.env.production`, private keys, Terraform state, Terraform plans, or real production data.
- Use synthetic data in the public demo.
- Keep PostgreSQL and Redis on the internal Docker network in production.
- Only Caddy publishes host ports 80 and 443.
- Use OIDC temporary credentials for GitHub-to-AWS deployment.
- Keep the EC2 instance manageable through SSM; do not open SSH unless there is a deliberate, time-limited operational reason.
- Treat the uploaded project archive as sensitive: it contains local environment files and Terraform state artifacts even though these are ignored by Git. Rotate credentials if the archive has been distributed beyond a trusted environment.

## Documentation

- [Product requirements](docs/PRODUCT_REQUIREMENTS.md)
- [User stories](docs/USER_STORIES.md)
- [API conventions](docs/API_CONVENTIONS.md)
- [Architecture decision — modular monolith](docs/architecture/0001-modular-monolith.md)
- [AI architecture](docs/ai/AI_ARCHITECTURE.md)
- [AI security](docs/ai/AI_SECURITY.md)
- [AI evaluation](docs/ai/AI_EVALUATION.md)
- [AI operations](docs/ai/AI_OPERATIONS.md)
- [AI limitations](docs/ai/AI_LIMITATIONS.md)
- [Threat model](docs/security/THREAT_MODEL.md)
- [Stages 1–9](docs/)
- [Stage 8 — current implementation status](docs/stage8.md)
- [Stage 9 — quality, AWS, CI/CD, and operations](docs/stage9.md)
- [Contributing guide](CONTRIBUTING.md)
- [Final project specification](WorkFlow_SaaS_Documentacion.docx)

## Roadmap and final status

| Stage | Scope | Status |
|---|---|---|
| 1 | Foundations and architecture | Implemented |
| 2 | Identity, organizations, and security | Implemented |
| 3 | CRM and commercial model | Implemented |
| 4 | Tasks and business rules | Implemented |
| 5 | Workflows, approvals, and audit | Implemented |
| 6 | Asynchronous processing and integrations | Implemented |
| 7 | Frontend, localization, and themes | Implemented |
| 8 | AI assistants, RAG, agents, and UI | **Partial — API integration and indexing triggers pending** |
| 9 | Quality, AWS deployment, CI/CD, and release documentation | Deployed; CI/CD verified; E2E and operational-hardening gaps remain |

## License

No license file is included yet. All rights are reserved unless a license is added to the repository.
