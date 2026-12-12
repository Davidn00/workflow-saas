
# WorkFlow SaaS — Security Threat Model

## 1. Scope

This document describes the primary threats associated with
identity, authentication, authorization, and tenant isolation.

## 2. Assets

- User credentials.
- Authentication sessions.
- Refresh tokens.
- Email verification tokens.
- Password recovery tokens.
- Organization membership data.
- Role assignments.
- Business information belonging to each organization.

## 3. Threats and mitigations

| Threat | Mitigation |
|---|---|
| Password disclosure | Argon2id hashing |
| Credential brute force | Account lockout and rate controls |
| JWT forgery | Signed tokens and signature verification |
| Session theft | Short token lifetime and revocation |
| Refresh token replay | Rotation and family revocation |
| Account enumeration | Generic authentication and recovery responses |
| Invitation theft | Random tokens, hashes, expiration and email matching |
| Privilege escalation | Server-side permission checks |
| IDOR | Organization membership validation |
| Cross-tenant access | Organization-scoped queries |
| Invalid relationships | Foreign keys and composite constraints |
| Secret leakage | No credentials or tokens in logs |
| Concurrent decisions | Database transactions and row locking |

## 4. Trust boundaries

### Boundary A — Public API

Unauthenticated users can access registration and login.

Protected operations require valid access tokens.

### Boundary B — Organization context

The organization identifier supplied by the client is untrusted.

It must be validated against the authenticated user's
active membership.

### Boundary C — Database

PostgreSQL enforces persistence and relational integrity.

Application queries must explicitly include organization scope.

### Boundary D — Background workers

Workers must validate the event, expiration, and organization
context before performing operations.

Email delivery must decrypt sensitive payloads only inside
trusted worker processes.

## 5. Security invariants

1. Passwords are never stored in plaintext.
2. Refresh tokens are never stored in plaintext.
3. One-time tokens are single-use.
4. Revoked sessions cannot authenticate.
5. Suspended memberships cannot access protected resources.
6. Organization identifiers do not grant authorization.
7. Users cannot assign themselves higher privileges.
8. Organization-owned resources cannot be accessed across tenants.
9. Sensitive values must not appear in logs.
10. Administrative operations must be auditable.

## 6. Residual risks

- IP-based rate limiting requires a dedicated implementation.
- PostgreSQL RLS is not enabled.
- Email delivery reliability depends on the Stage 6 worker.
- Platform-level administration requires additional controls.
- Production security requires deployment-specific secret management.

## 7. Security testing

Security-sensitive changes must include negative tests.

A successful test suite must demonstrate that unauthorized
operations fail, not only that authorized operations succeed.
