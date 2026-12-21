
# Stage 8 — Intelligent AI Assistants

## Objective

Integrate secure, verifiable and cost-controlled AI assistants
into WorkFlow SaaS.

## Part 29 — LLM Gateway

- [x] Provider-independent LLM contract designed.
- [x] Ollama provider designed.
- [x] Mock provider designed.
- [x] Versioned prompts defined.
- [x] Usage telemetry models defined.
- [ ] Structured generation and streaming integration verified.
- [ ] Concurrent quota reservation verified.

## Part 30 — Conversational RAG

- [x] Knowledge document and chunk models designed.
- [x] pgvector integration designed.
- [x] Asynchronous indexing designed.
- [x] Hybrid retrieval designed.
- [x] Conversation persistence designed.
- [ ] Resource-level authorization integration verified.
- [ ] Uploaded-document storage and ingestion integrated.
- [ ] Cross-tenant PostgreSQL integration tests passed.
- [ ] Citation evaluation passed.

## Part 31 — Agents and Copilots

- [x] Pydantic tool contracts defined.
- [x] Bounded agent execution designed.
- [x] Human-confirmed action proposals designed.
- [x] CRM Copilot capability profile defined.
- [x] Task Assistant capability profile defined.
- [x] Approvals Assistant read-only profile defined.
- [ ] All tool handlers integrated with domain services.
- [ ] Proposal confirmation concurrency tested.
- [ ] Transactional audit integration verified.

## Part 32 — Interface and Evaluation

- [x] React chat interface designed.
- [x] SSE client designed.
- [x] Citation components designed.
- [x] Proposal preview designed.
- [x] Spanish and English translations defined.
- [x] Evaluation datasets defined.
- [ ] Backend SSE endpoints integrated.
- [ ] Feedback persistence integrated.
- [ ] Adversarial security tests passed.
- [ ] Frontend tests passed.
- [ ] CI evaluation integration completed.

## Architecture

- FastAPI modular monolith.
- PostgreSQL and pgvector.
- Redis and Celery.
- Ollama local inference.
- React and TypeScript.
- Existing organization context and RBAC.

## Security invariants

1. No unauthorized source enters the LLM context.
2. No cross-organization retrieval.
3. No model-generated SQL.
4. No autonomous write operations.
5. No autonomous approval decisions.
6. All executed AI actions are audited.
7. Provider secrets remain server-side.

## Completion status

The stage is considered complete only after all mandatory
integration tests, security tests, evaluation tests and
frontend checks pass.
