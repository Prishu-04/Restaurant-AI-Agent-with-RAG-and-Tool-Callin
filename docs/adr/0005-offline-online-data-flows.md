# ADR 0005: Separate Offline and Online Data Flows

- **Status:** Accepted in Phase 0
- **Date:** 2026-12-23

## Context

Seed and knowledge ingestion are batch operations with different resource and failure characteristics from customer requests. Running ingestion on every API startup could create nondeterminism, delay readiness, or expose partial document versions.

## Decision

Keep synthetic seeding, document parse/chunk/embed/upsert, and evaluation as explicit CLI/offline jobs. Online API requests use persisted state, structured repositories, retrieval, and bounded provider calls. Re-ingestion is hash/version-aware and transactional; startup does not blindly reseed or ingest.

## Consequences

The same application use cases and ports can be invoked by distinct inbound adapters. Setup and deployment documentation must show explicit migration/seed/ingest steps. Readiness reflects required runtime dependencies and migration compatibility, not whether an operator has silently run a batch job.
