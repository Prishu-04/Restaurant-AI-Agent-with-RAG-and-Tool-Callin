# ADR 0003: Provider Adapters and Multilingual Embeddings

- **Status:** Accepted in Phase 0
- **Date:** 2026-12-23

## Context

The project requires multilingual retrieval, a hosted model suitable for a CPU-only demo, and optional provider substitution without coupling business rules to SDKs.

## Decision

Declare application-owned ports for LLM completion/tool calling and embeddings. Use Gemini as the initial hosted LLM provider and keep Ollama optional behind a separate capability-checked adapter. Use `sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2` as the target local embedding model with exactly 384 finite dimensions. Provider and embedding SDK types remain in outbound adapters. Live SDK method choices and model capabilities must be checked against current documentation during implementation.

## Consequences

Fake adapters can support deterministic orchestration tests without credentials. Runtime calls need bounded timeout/context/tool turns and safe failure mapping. Language and tool-call quality require actual evaluation; this decision makes no quality claim. A Gemini key, if used, belongs only in local/deployment secret configuration.
