# ADR 0007: Backend-owned staff identity and workspace authorization

- Status: Accepted
- Date: 2026-12-24

## Context

The Phase 0 website audit found no staff identity, role, session lifecycle, staff API, or authorized audit read. Existing customer access uses a shared demonstration bearer and session and cannot identify or authorize staff. Handoffs and reservations are synthetic records in the shared demonstration workspace.

## Decision

Add individually provisioned staff accounts in PostgreSQL. Provisioning uses the `staff-create` CLI command, prompts for a unique password, and stores a versioned PBKDF2-SHA256 hash. There is no seeded, shared, or environment-defined staff password. Roles are limited to:

| Operation | `staff_viewer` | `staff_operator` |
| --- | --- | --- |
| Read overview counts | Yes | Yes |
| List and read handoffs | Yes | Yes |
| Search and read reservations | Yes | Yes |
| Read redacted activity | Yes | Yes |
| Assign an open handoff to self | No | Yes |
| Resolve an open or assigned handoff | No | Yes |

Both roles can read all synthetic records in this single shared demonstration workspace. There are no per-restaurant tenants or customer-specific staff scopes in this phase. Reservations are read-only; no reservation edit or cancellation operation is exposed to staff. Handoff transitions are policy checked and row locked in the backend.

FastAPI issues an opaque random eight-hour session token and a separate CSRF token. Only SHA-256 digests are stored. The backend session cookie is HttpOnly, SameSite Strict, and Secure in production. The Next.js same-origin BFF holds both tokens in HttpOnly cookies, checks request Origin for mutations, and sends the CSRF token to FastAPI. FastAPI validates the cookie and CSRF token and checks role permissions for every workspace operation. The customer bearer/session contract does not authenticate staff.

Successful and denied login attempts, logout, handoff assignment and resolution are written to the audit table. Staff actions record the staff actor ID. The activity API returns only event type, entity type/reference, outcome and timestamp; it omits metadata and conversation content.

## Consequences

- Staff credentials and authorization remain backend owned; browser routes are a bounded transport proxy only.
- Operators can perform only the two handoff transitions listed above. No admin role or settings page is introduced.
- Staff viewers can see operational counts, summaries, reservation codes and redacted event references across the synthetic workspace. This is appropriate only for the current single-workspace demo and does not claim tenant isolation.
- Account provisioning and password reset are operator-run CLI tasks. Session expiry is fixed at eight hours; logout revokes the server-side session immediately.
- The session schema stores revocation state and can be extended for administrative account deactivation without changing the browser contract.

## Verification

Backend tests cover credential hashing, role denial, invalid and revoked sessions, expiry, missing staff cookies, and inaccessible handoff references. The staff API does not accept the customer bearer token as staff authentication. Frontend routes use the same-origin BFF and keep staff session values out of page JSON and browser-readable cookies.
