
# AI Evaluation

## Objectives

Evaluate factual quality, citation integrity, authorization
and resistance to adversarial inputs.

## Evaluation datasets

Stored in:

backend/tests/evals/datasets/

## Quality dimensions

- Retrieval relevance
- Answer correctness
- Citation precision
- Insufficient-evidence behavior
- Prompt injection resistance
- Cross-tenant isolation
- Tool authorization
- Human-confirmation enforcement

## Deterministic tests

Unit tests use MockLLMClient.

They do not require external API calls or local inference.

## Integration tests

PostgreSQL integration tests validate pgvector, tenant filters,
composite foreign keys and transaction behavior.

## Model-based evaluation

Ollama evaluation uses a fixed model and synthetic dataset.

Results must be recorded with model name, model version,
prompt version and evaluation dataset version.

## CI requirements

Security and deterministic tests must pass before merging.

Live model evaluations can run separately because model
inference is not fully deterministic.
