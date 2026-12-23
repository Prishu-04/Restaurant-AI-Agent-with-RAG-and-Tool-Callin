# ADR 0004: Confirmation-Gated Business Writes

- **Status:** Accepted in Phase 0
- **Date:** 2026-12-23

## Context

An LLM may misunderstand intent or produce malformed tool arguments. Reservation creation/cancellation must not occur solely from model output.

## Decision

The model may invoke typed proposal-only tools. The application stores a pending action snapshot; UI presents the exact proposed action; a separate authenticated API request is required to confirm or reject. The confirmation use case validates session ownership, action type and payload, status, expiry, idempotency, and current business constraints. One transaction commits the business mutation, action result, and audit event. Confirmation/execute is never registered as an LLM tool.

## Consequences

No success is claimed before the transaction succeeds. Rejection, expiry, replay, unauthorized access, and stale availability must not create an unintended write. The lifecycle requires transactional persistence and concurrency/security tests. This safety boundary is non-negotiable even if other demo scope is reduced.
