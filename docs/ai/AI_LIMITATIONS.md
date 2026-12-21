
# AI Limitations and Risks

## Hallucinations

LLMs can produce incorrect statements even when retrieval
returns relevant evidence.

Citations improve traceability but do not guarantee correctness.

## Prompt injection

Malicious instructions may appear inside business records
or uploaded documents.

Retrieved content must always be treated as untrusted.

## Retrieval quality

Embedding similarity is not a probability of correctness.

Retrieval thresholds require empirical calibration.

## Local inference

Local inference avoids per-request commercial API charges,
but requires sufficient memory, CPU or GPU resources.

## Privacy

Sensitive source data must not be exposed to unauthorized users.

## Autonomous operations

AI cannot autonomously create, update, approve or reject
business resources.

## Model availability

Inference can fail because Ollama or the configured model
is unavailable.

## Documents

Document ingestion requires private file storage, format
validation, size limits and malware scanning.

## Human oversight

Users remain responsible for reviewing AI-generated summaries,
recommendations and proposed changes.
