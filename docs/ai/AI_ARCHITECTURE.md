
# AI Architecture

## Overview

WorkFlow SaaS integrates AI capabilities through its modular
monolith architecture.

AI does not bypass business services, authorization or tenant
isolation.

## Components

- LLM Gateway: provider-independent generation interface.
- Ollama: local inference and embeddings.
- PostgreSQL: persistent data and pgvector storage.
- RAG: hybrid retrieval with organization and permission filters.
- Celery: asynchronous indexing and maintenance.
- Agent Engine: bounded tool orchestration.
- Action Proposals: human-confirmed business operations.
- React: conversational interface and source navigation.

## Knowledge sources

Supported source types:

- Customers
- Customer notes
- Commercial opportunities
- Tasks
- Task comments
- Private documents, once document storage is integrated

## Retrieval pipeline

1. Authenticate user.
2. Resolve active organization.
3. Check AI usage quota.
4. Resolve resource permissions.
5. Generate question embedding.
6. Perform hybrid retrieval.
7. Validate source versions.
8. Build bounded context.
9. Generate response.
10. Validate citations.
11. Persist conversation and telemetry.

## Agent execution

Agents can invoke only registered tools.

Read operations execute through domain services.

Write operations produce proposals and require explicit
human confirmation.

## Infrastructure

- PostgreSQL + pgvector
- Redis
- Celery AI worker
- Ollama
- FastAPI
- React + TypeScript

## Data ownership

Every conversation, knowledge document, chunk and proposal
is associated with an organization.

Conversation ownership is additionally restricted to its user.
