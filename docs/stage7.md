# Stage 7 — Frontend and User Experience

## 1. Objective

Deliver a responsive React web application that allows users to complete the principal WorkFlow SaaS business processes without manually calling the REST API.

The application supports Spanish and English, light and dark themes, and automatic system appearance.

## 2. Technology stack

### Frontend

- React 19
- TypeScript
- Vite
- Tailwind CSS 4
- shadcn/ui
- React Router
- TanStack Query
- Axios
- React Hook Form
- Zod
- i18next
- react-i18next
- Lucide React
- Vitest
- React Testing Library
- jsdom

### Backend integration

- FastAPI
- REST API v1
- PostgreSQL
- SQLAlchemy
- Pydantic
- Existing identity, authorization and organization modules

## 3. Frontend architecture

The frontend follows a feature-based modular architecture.

- `src/app`: application composition, routing and layouts.
- `src/components`: reusable UI components.
- `src/features`: domain-specific screens and operations.
- `src/hooks`: reusable hooks.
- `src/i18n`: translation resources and initialization.
- `src/lib`: API, authentication and formatting utilities.
- `src/providers`: application state providers.
- `src/styles`: global styles.
- `src/types`: API contracts.
- `src/test`: test setup.

## 4. Authentication

The frontend integrates:

- `POST /auth/register`
- `POST /auth/login`
- `POST /auth/refresh`
- `POST /auth/logout`
- `GET /users/me`
- `POST /auth/password-reset/request`
- `POST /auth/password-reset/confirm`

Access tokens remain in memory.

Refresh tokens are stored in sessionStorage and rotated by the backend.

The HTTP client coordinates concurrent 401 responses through a shared refresh promise.

The application restores authenticated sessions after page reload and clears credentials and cached user data after logout or failed refresh.

## 5. Organization context and authorization

The active organization is sent using:

`X-Organization-ID`

The frontend loads available organizations and retrieves the validated context through:

`GET /organizations/current/context`

Effective permissions are used to control navigation and action visibility.

Organization changes clear the previous tenant's cached data before loading the new context.

Backend authorization remains authoritative.

## 6. Preferences and internationalization

Supported locales:

- `es`
- `en`

Namespaces:

- `common`
- `auth`
- `organizations`
- `dashboard`
- `crm`
- `tasks`
- `approvals`
- `admin`

Static component translation keys are checked automatically.

The application synchronizes language preferences with:

- `GET /users/me/preferences`
- `PATCH /users/me/preferences`

## 7. Theme system

Supported themes:

- `light`
- `dark`
- `system`

Tailwind CSS 4 uses a class-based dark variant.

shadcn/ui design tokens are defined using CSS variables.

The initial theme script applies the saved preference before React renders.

The system mode observes operating system appearance changes.

## 8. CRM

Implemented operations:

- Customer creation.
- Customer search and pagination.
- Customer detail.
- Customer editing.
- Customer archiving.
- Contact creation.
- Contact listing.
- Contact editing.
- Contact deletion.
- Internal customer notes.
- Opportunity creation.
- Opportunity editing.
- Opportunity search and pagination.
- Opportunity stage transitions.
- Loss reason validation.
- Dashboard commercial metrics.

Contacts remain scoped to their customer.

Customer activity currently uses internal notes; a unified CRM activity endpoint is outside the available API contract.

## 9. Tasks

Implemented operations:

- Personal task listing.
- Team task listing.
- Task creation.
- Task editing.
- Task assignment and reassignment.
- Task status transitions.
- Task comments.
- Task history.

Version-based concurrency is enforced using `expected_version`.

## 10. Approvals

Implemented operations:

- Published workflow selection.
- Published version selection.
- Approval request creation.
- Approval listing and filtering.
- Approval detail.
- Approval step visualization.
- Approval decisions.
- Decision history.
- Approval cancellation.

Decision and cancellation operations respect `expected_version`.

## 11. Organization administration

Implemented operations:

- Organization selection.
- Organization onboarding.
- Member listing.
- Role listing.
- Invitations.
- Invitation revocation.
- Membership role changes.
- Membership suspension and activation.

Only backend-authorized roles can execute administrative operations.

## 12. Audit

Audit visualization uses:

`GET /audit/events`

The route and API endpoint require `audit:read`.

Audit records remain read-only.

## 13. Error handling

The Axios client centralizes authentication, organization headers, locale and refresh behavior.

Backend `error.code` values are translated using the frontend catalogs.

Loading, error, empty and success states use reusable components.

## 14. Testing strategy

### Frontend

- Authentication provider tests.
- Session restoration tests.
- Concurrent HTTP refresh tests.
- Organization switching tests.
- Permission visibility tests.
- Language navigation tests.
- Theme persistence tests.
- Translation key validation.
- CRM form tests.
- Task operation tests.
- Approval interaction tests.

### Backend

- Authentication and session tests.
- Organization context tests.
- Tenant isolation tests.
- RBAC tests.
- CRM tests.
- Task tests.
- Version concurrency tests.
- Approval tests.
- Membership administration tests.
- Audit authorization tests.
- Preferences persistence tests.

Backend security tests use FastAPI TestClient and an isolated test database.

## 15. Definition of Done

### Part 25 — Frontend foundation

- [ ] React, TypeScript and Vite configured.
- [ ] Tailwind CSS 4 and shadcn/ui integrated.
- [ ] Routing and layouts verified.
- [ ] Reusable feedback components verified.
- [ ] HTTP error handling verified.
- [ ] i18next namespaces verified.
- [ ] ES/EN translation checker passes.
- [ ] Light, dark and system themes pass tests.
- [ ] Initial theme script verified.
- [ ] Preferences synchronize with the user profile.

### Part 26 — Authentication and organization

- [ ] Registration.
- [ ] Login.
- [ ] Password recovery.
- [ ] Session restoration.
- [ ] Logout revocation.
- [ ] Organization selection.
- [ ] User and role display.
- [ ] Language controls on public and authenticated screens.
- [ ] Theme controls on public and authenticated screens.
- [ ] Translated API errors.
- [ ] Protected routes.
- [ ] Permission-aware actions.
- [ ] Backend authorization verified.

### Part 27 — Dashboard and CRM

- [ ] Dashboard metrics.
- [ ] Customer list.
- [ ] Customer search and pagination.
- [ ] Customer create/edit/archive.
- [ ] Customer detail.
- [ ] Contact create/read/edit/delete.
- [ ] Internal notes.
- [ ] Opportunity create/edit.
- [ ] Opportunity stage transitions.
- [ ] Loss reason validation.
- [ ] Localized dates, numbers and currencies.
- [ ] Responsive layout.

### Part 28 — Tasks, approvals and administration

- [ ] Personal and team task views.
- [ ] Task creation and editing.
- [ ] Task assignment.
- [ ] Task state transitions.
- [ ] Task comments.
- [ ] Task history.
- [ ] Pending approvals.
- [ ] Approval decisions.
- [ ] Decision history.
- [ ] Approval cancellation.
- [ ] Member administration.
- [ ] Invitation management.
- [ ] Role changes.
- [ ] Audit access restrictions.
- [ ] Permission errors.
- [ ] ES/EN visual verification.
- [ ] Light/dark visual verification.

## 16. Verification commands

Frontend:

```bash
npm ci
npm run i18n:check
npm run typecheck
npm test
npm run build
```

Backend:

```bash
uv run pytest
uv run ruff check .
uv run ruff format --check .
```

## 17. Closure policy

Stage 7 is considered complete only when all applicable implementation, integration, security and visual verification tasks have passed.

A source-code change is not evidence that a test has passed.

The final closure must include the executed test results and documented known limitations.