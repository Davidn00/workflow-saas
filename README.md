
# WorkFlow SaaS

Multi-tenant business operations platform for customer management,
task coordination, and approval workflows.

## Project status

Stage 1 — Foundations and Architecture.

## Product overview

WorkFlow SaaS provides small businesses with a centralized workspace
to manage:

- Customers, contacts, and commercial opportunities.
- Team members, responsibilities, and tasks.
- Configurable workflows and approval requests.
- Audit trails and operational notifications.
- Organization-level preferences.
- AI-assisted information retrieval and business operations.

The application is designed as a secure multi-tenant SaaS platform.

## Core principles

- Modular monolith architecture.
- Explicit business rules.
- Organization-scoped data access.
- Least-privilege authorization.
- Transactional data integrity.
- Automated testing.
- Reproducible development environments.
- Human confirmation for AI-proposed write operations.

## Technology stack

### Backend

- Python 3.12+
- FastAPI
- Pydantic v2
- SQLAlchemy 2.x
- PostgreSQL
- Alembic
- Redis
- Celery
- Pytest
- HTTPX
- Ruff
- mypy

### Frontend

- React
- TypeScript
- Vite
- Tailwind CSS
- shadcn/ui
- i18next / react-i18next

### Infrastructure

- Docker
- Docker Compose
- GitHub Actions
- AWS
- Terraform

### AI architecture

- LLM provider abstraction.
- Retrieval-augmented generation.
- PostgreSQL with pgvector.
- Tool calling.
- Human-in-the-loop actions.
- Evaluation and guardrails.

## Repository structure

```text
workflow-saas/
├── backend/
│   ├── app/
│   ├── migrations/
│   ├── tests/
│   ├── pyproject.toml
│   └── uv.lock
├── frontend/
├── docs/
├── infra/
├── .github/
├── docker-compose.yml
├── .env.example
└── README.md
```

## Prerequisites

- Python 3.12+
- uv
- Docker Desktop
- Node.js LTS
- npm
- Git

## Local setup

### 1. Clone the repository

```bash
git clone https://github.com/Davidn00/workflow-saas.git
cd workflow-saas
```

### 2. Configure environment variables

Copy `.env.example` to `.env`.

Update the local PostgreSQL password and ensure that `DATABASE_URL`
uses the same credentials.

### 3. Start infrastructure

```bash
docker compose up -d
docker compose ps
```

### 4. Install backend dependencies

```bash
cd backend
uv sync
```

### 5. Apply database migrations

```bash
uv run alembic upgrade head
```

### 6. Run the API

```bash
uv run uvicorn app.main:app --reload
```

The API will be available at:

- API root: http://127.0.0.1:8000/
- Swagger UI: http://127.0.0.1:8000/docs
- ReDoc: http://127.0.0.1:8000/redoc
- OpenAPI: http://127.0.0.1:8000/openapi.json

### 7. Run backend checks

From `backend/`:

```bash
uv run pytest
uv run ruff check .
uv run ruff format --check .
uv run mypy app
```

### 8. Run frontend checks

From `frontend/`:

```bash
npm install
npm run typecheck
npm run build
```

## Health endpoints

| Endpoint | Purpose |
|---|---|
| `/api/v1/health` | Application process health |
| `/api/v1/health/ready` | PostgreSQL and Redis readiness |

## Documentation

- `docs/PRODUCT_REQUIREMENTS.md`
- `docs/USER_STORIES.md`
- `docs/API_CONVENTIONS.md`
- `docs/architecture/0001-modular-monolith.md`
- `CONTRIBUTING.md`

## Development conventions

- English for source code and public technical documentation.
- Conventional Commits.
- Feature branches for new functionality.
- Business rules belong in application/domain services, not HTTP routes.
- Database schema changes require Alembic migrations.
- Security-sensitive behavior requires negative tests.

## Security

Never commit:

- `.env` files.
- Credentials or API keys.
- Private certificates.
- Production data.
- Virtual environments.

The public demonstration must use synthetic data.

## Roadmap

1. Foundations and Architecture.
2. Identity, Organizations, and Security.
3. CRM.
4. Task Management.
5. Workflows, Approvals, and Audit.
6. Asynchronous Processing and Integrations.
7. Frontend.
8. AI Assistants.
9. Production and Portfolio.

## License

License selection pending.
