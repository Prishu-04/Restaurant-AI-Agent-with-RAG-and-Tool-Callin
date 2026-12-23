# ADR 0006: Fixed 384-Dimensional Multilingual Embeddings

- **Status:** Accepted in Phase 0
- **Date:** 2026-12-23

## Context

English and Hindi policy/menu retrieval is an MVP goal, and vectors need a stable storage contract shared by ingestion and query paths.

## Decision

Target `sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2`, storing 384-dimensional finite vectors. Validate dimensions and values at the embedding boundary. Treat model/version changes as corpus migrations requiring re-embedding/versioning and measured retrieval evaluation. Do not assume language parity from model metadata.

## Consequences

The database vector column and adapter validation share a fixed dimension. Incompatible vectors fail safely instead of being silently mixed. Model downloads may require network access on first run, and actual English/Hindi Recall@K must be reported from the project evaluation set.
