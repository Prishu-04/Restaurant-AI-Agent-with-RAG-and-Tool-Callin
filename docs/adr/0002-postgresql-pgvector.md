# ADR 0002: PostgreSQL and pgvector Source-of-Truth Split

- **Status:** Accepted in Phase 0
- **Date:** 2026-12-23

## Context

The system needs transactional operational records and document retrieval while keeping deployment simple for a small synthetic corpus.

## Decision

Use PostgreSQL as the authoritative store for menu, orders, reservations, sessions, pending actions, handoffs, and audit records. Use pgvector in that PostgreSQL service for versioned document chunks and 384-dimensional embeddings only. Live operational facts must come from relational use cases. Start with exact vector search; add approximate indexes only after measurements and an ADR.

## Consequences

One private database service supports transactional writes and retrieval. Alembic migrations and an application Unit of Work govern schema and atomic workflows. Retrieval chunks cannot override structured facts. Database/vector access stays behind outbound persistence adapters and is never exposed to UI or model providers.
