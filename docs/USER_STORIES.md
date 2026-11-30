
# WorkFlow SaaS — Initial User Stories

## Identity and organizations

### US-001 — Register an account
As a new user, I want to register an account so that I can access WorkFlow SaaS.

Acceptance criteria:
- The user provides valid registration data.
- Duplicate normalized email addresses are rejected.
- Passwords are never stored in plaintext.
- Successful registration returns an appropriate response.

### US-002 — Create an organization
As a user, I want to create an organization so that I can manage my company's workspace.

Acceptance criteria:
- The creator becomes the initial Organization Owner.
- The organization has an independent workspace.
- Organization-owned resources require an organization context.

### US-003 — Belong to multiple organizations
As a user, I want to belong to multiple organizations so that I can work with different teams.

Acceptance criteria:
- Memberships are independent.
- Suspended memberships cannot authorize protected operations.
- The active organization is explicit in the request context.

## Authorization

### US-004 — Manage organization members
As an Organization Owner or authorized Admin, I want to invite members and assign permitted roles.

Acceptance criteria:
- Only authorized users can manage memberships.
- Invitations have expiration and secure tokens.
- Role changes are auditable.

### US-005 — Enforce resource permissions
As an organization member, I want access to depend on my permissions so that unauthorized operations are rejected.

Acceptance criteria:
- Authorization is enforced by the backend.
- Resource ownership and organization context are validated.
- Cross-organization access is denied.

## CRM

### US-006 — Manage customers
As an authorized user, I want to create and manage customers so that commercial information is centralized.

Acceptance criteria:
- Customer records belong to one organization.
- List endpoints support pagination.
- Filters and ordering use allowlisted fields.
- Customer changes preserve audit information.

### US-007 — Manage commercial opportunities
As an authorized user, I want to track opportunities so that I can monitor the sales pipeline.

Acceptance criteria:
- Opportunities belong to an organization and customer.
- Amount and currency are explicit.
- Stage transitions follow defined rules.

## Tasks

### US-008 — Coordinate tasks
As a Manager, I want to assign tasks to team members so that responsibilities are clear.

Acceptance criteria:
- Assignees must be active members of the same organization.
- Tasks include priority and due date.
- Invalid state transitions are rejected.

### US-009 — Track task history
As an authorized user, I want to inspect task changes so that operational activity is traceable.

Acceptance criteria:
- Relevant changes identify the actor and timestamp.
- Comments are associated with their author.
- Unauthorized users cannot modify restricted fields.

## Workflows and approvals

### US-010 — Publish workflow versions
As an authorized Manager, I want to publish workflow versions so that approval processes remain consistent.

Acceptance criteria:
- Published versions are immutable.
- New changes create a new version.
- Existing approval requests retain their original version.

### US-011 — Decide an approval
As an authorized approver, I want to approve or reject a request so that business decisions are controlled.

Acceptance criteria:
- The actor must be an authorized approver.
- Decisions cannot be duplicated.
- State changes are transactional.
- The decision is recorded in the audit trail.

## Preferences

### US-012 — Change interface language
As a user, I want to switch between English and Spanish so that I can use the application in my preferred language.

Acceptance criteria:
- The language selector is available in the public interface.
- The preference persists.
- Dates, numbers, and messages respect the selected locale.

### US-013 — Change interface theme
As a user, I want to choose light, dark, or system theme so that the interface matches my preference.

Acceptance criteria:
- All three options are available.
- System mode follows operating system changes.
- The preference persists.

## AI assistants

### US-014 — Ask questions about workspace data
As an authorized user, I want to ask questions about my organization's information so that I can find relevant data faster.

Acceptance criteria:
- Retrieval respects organization boundaries and permissions.
- Answers include source references.
- The assistant does not receive unauthorized information.

### US-015 — Confirm proposed actions
As a user, I want to review and confirm actions proposed by an assistant so that AI cannot modify business data without my approval.

Acceptance criteria:
- Write actions are presented as proposals.
- Explicit confirmation is required.
- Actions execute using the user's permissions.
- Execution is auditable.

### US-016 — Review approval information with AI
As an approver, I want an assistant to summarize a request so that I can make an informed decision.

Acceptance criteria:
- The assistant can summarize authorized information.
- The assistant cannot approve or reject requests.
- The final decision remains a human action.
