# Stage 8 — Intelligent AI Assistants (implementation status)

**Status: partially implemented; not complete end-to-end.**

This document supersedes the earlier checklist that marked several AI components as designed while leaving their implementation status unclear. It distinguishes source-code foundations from an operational assistant feature.

## Implemented foundations

### Part 29 — LLM Gateway

- [x] Provider-independent LLM client contract.
- [x] Ollama client and deterministic mock client.
- [x] Provider factory and environment configuration.
- [x] Versioned Spanish and English prompt files.
- [x] Prompt registry.
- [x] Usage and organization quota models/services.
- [x] Unit tests for the LLM gateway and prompt registry.

**Not verified as a complete production feature:** a registered HTTP conversation endpoint is absent, and the public production configuration supplied in the archive selects `AI_PROVIDER=mock`.

### Part 30 — Conversational RAG

- [x] Knowledge-document and knowledge-chunk models.
- [x] PostgreSQL/pgvector migration and vector embedding support.
- [x] Text chunking and indexing service.
- [x] Hybrid retrieval and context-building services.
- [x] Citation validation service.
- [x] Celery task for indexing an individual source.
- [x] Deterministic tests for chunking, citations, RAG preprocessing, and tenant isolation.

The source registry supports these business-resource types:

- Customers.
- Customer notes.
- Commercial opportunities.
- Tasks.
- Task comments.

**Known gaps:**

- [ ] Private uploaded-document storage and ingestion are not implemented.
- [ ] Domain create/update/archive operations do not currently enqueue indexing automatically; the indexing task exists, but a repository search found no business-module caller.
- [ ] End-to-end retrieval through a user-facing assistant HTTP endpoint is not available because the assistant router is not registered.

### Part 31 — Agents and copilots

- [x] Pydantic tool schemas and explicit tool registry.
- [x] Agent execution and bounded-step foundations.
- [x] CRM, task, and approvals assistant capability profiles.
- [x] Action-proposal data model and service foundations.
- [x] Human-confirmation design in the domain layer.

**Known gaps:**

- [ ] Assistant HTTP endpoints are not registered in `backend/app/api/v1/router.py`.
- [ ] Proposal confirmation/rejection cannot be completed through the current public API.
- [ ] End-to-end tool execution through an authenticated request has not been verified.

### Part 32 — Interface and evaluation

- [x] React assistant page and chat components.
- [x] SSE client implementation in the frontend.
- [x] Citation and action-proposal presentation components.
- [x] Spanish and English assistant translations.
- [x] Deterministic evaluation tests for citations, prompt injection, proposal safety, RAG preprocessing, and tenant isolation.

**Known gaps:**

- [ ] `frontend/src/features/assistants/assistant.api.ts` calls `/assistants/...` endpoints, but no corresponding backend router is present in the supplied source tree.
- [ ] The Playwright configuration and four E2E spec files in the supplied archive are empty placeholders.
- [ ] Feedback persistence and the full assistant interaction have not been verified end-to-end.
- [ ] Live-provider model evaluations are not part of the CI run; deterministic tests use the mock provider.

## Production configuration found in the supplied archive

The supplied `.env.production` file contains:

- `AI_PROVIDER=mock`
- `EMAIL_ENABLED=false`

This is appropriate for a controlled demo without external LLM or SMTP costs, but it means the deployed environment should not be presented as running a live LLM integration or sending transactional email.

## Required work before declaring Stage 8 complete

1. Implement and register an authenticated assistant router for conversation creation/listing, message streaming, feedback, and action-proposal confirmation/rejection.
2. Resolve the active organization and user permissions on every assistant request; never trust organization or actor IDs supplied only in request bodies.
3. Connect CRM/task mutations to idempotent Celery indexing jobs, including deletion/archive handling and stale-chunk removal.
4. Add private document storage, upload validation, ingestion, and retention before claiming document RAG.
5. Add PostgreSQL-backed integration tests for tenant isolation, permissions, pgvector retrieval, and proposal concurrency.
6. Add frontend E2E tests with a deterministic backend/provider and execute them in CI.
7. Validate a non-mock provider separately, with token/cost limits and explicit operational controls.

## Security invariants to preserve

- RAG retrieval must filter by organization and resource permissions before model context is built.
- Treat user prompts and retrieved content as untrusted input.
- Never allow model-generated SQL.
- Route tools through existing domain services and RBAC checks.
- Require explicit human confirmation for write proposals.
- Never let an assistant approve or reject an approval request.
- Keep provider credentials on the backend.
- Bound input/output tokens, context size, tool calls, execution time, and organization quotas.

## Evidence in the repository

Relevant implementation areas:

- `backend/app/core/llm/`
- `backend/app/modules/assistants/`
- `backend/app/modules/assistants/rag/`
- `backend/app/modules/assistants/agents/`
- `backend/migrations/versions/`
- `backend/tests/evals/`
- `frontend/src/features/assistants/`
- `docs/ai/`

The presence of these foundations is not equivalent to a fully deployed, end-to-end assistant API. Keep the status above until the required work is completed and tested.
