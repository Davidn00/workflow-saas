
# AI Operations

## Local requirements

- Docker Desktop
- PostgreSQL 16 with pgvector
- Redis
- Ollama
- Python 3.12+
- Node.js 22+

## Models

Chat:
qwen2.5:3b

Embeddings:
nomic-embed-text

The embedding model must produce vectors matching the
configured database dimension.

## Workers

AI indexing is isolated in the Celery queue named `ai`.

## Health checks

Verify:

- PostgreSQL connectivity
- pgvector extension
- Redis connectivity
- Ollama availability
- Chat model availability
- Embedding model availability
- Celery AI worker availability

## Usage monitoring

Monitor monthly requests, token consumption, provider
failures and latency by organization.

## Recovery

Failed indexing tasks may be retried.

Indexing must remain idempotent.

A source that is deleted or archived must not remain
available through stale knowledge chunks.
