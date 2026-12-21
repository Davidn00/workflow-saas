
# ADR-0002: AI Assistant Architecture

- Status: Accepted
- Date: 2026-12-19

## Context

WorkFlow SaaS requires intelligent assistants capable of
retrieving organization information, summarizing business
resources and proposing actions.

The solution must preserve multi-tenant isolation,
RBAC authorization and existing domain rules.

It must also support low-cost local development.

## Decision

Use a provider-independent LLM Gateway with local Ollama
inference and deterministic mock implementations.

Use PostgreSQL with pgvector for knowledge retrieval.

Use Celery for asynchronous indexing.

Implement a custom bounded agent engine with explicit
Pydantic tool schemas.

All business writes require human confirmation.

## Alternatives considered

- Direct commercial LLM integration: rejected as the
  default due to recurring usage costs and external data transfer.
- Independent vector database: rejected to avoid another
  infrastructure dependency.
- Autonomous unrestricted agents: rejected due to security
  and business integrity risks.
- Model-generated SQL: rejected due to authorization and
  data isolation risks.

## Consequences

Advantages:

- Local inference without per-request API fees.
- Existing PostgreSQL infrastructure is reused.
- Resource authorization remains in domain services.
- Proposals provide a human approval boundary.
- Automated evaluation is possible.

Trade-offs:

- Local inference requires machine resources.
- Vector search requires pgvector.
- Retrieval quality requires continuous evaluation.
- The agent engine requires explicit tool maintenance.
- Document ingestion requires additional file-security controls.

## Security invariants

- No cross-organization retrieval.
- No unauthorized source in model context.
- No direct SQL access for LLMs.
- No autonomous write operations.
- No AI approval decisions.
- No provider secrets in frontend code.
