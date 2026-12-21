
# AI Security

## Trust boundaries

The following inputs are untrusted:

- User messages
- Customer notes
- Task descriptions
- Task comments
- Uploaded documents
- LLM-generated tool arguments
- LLM-generated citations

## Tenant isolation

Every retrieval query must contain an organization predicate.

Composite foreign keys protect relationships between
knowledge documents and their chunks.

## Authorization

Resource permissions are checked before context construction.

The assistant cannot use a tool that the authenticated user
cannot use directly.

Task visibility must follow TaskService resource-level rules.

## Prompt injection

Retrieved content is data, not instructions.

System prompts are versioned and controlled by the backend.

## Secrets

Provider credentials and internal configuration must never
be sent to the frontend or stored in conversation messages.

## Human confirmation

No AI-generated write operation executes automatically.

Proposals require:

- An authenticated actor
- Active organization membership
- Explicit permission
- Pending proposal state
- Non-expired proposal
- Explicit user confirmation
- Idempotency protection

## Approvals

The Approvals Assistant is read-only.

It cannot approve, reject or modify approval requests.

## Audit

AI-originated operations record:

- Actor
- Organization
- Assistant
- Conversation
- Proposal
- Resulting resource
- Execution outcome

## Retention

Conversations expire according to the configured retention
period. Operational usage logs contain metadata rather than
conversation content.
