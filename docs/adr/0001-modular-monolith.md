# ADR 0001: Clean/Hexagonal Modular Monolith

- **Status:** Accepted in Phase 0
- **Date:** 2026-12-23

## Context

The MVP needs independently testable restaurant rules, replaceable infrastructure and model providers, and a reproducible local demo. Microservices would add deployment and operational complexity without measured scale or team-boundary need.

## Decision

Build one deployable Python application as a modular monolith using Clean/Hexagonal Architecture. Domain is framework-independent; application use cases depend on domain and application-owned ports; FastAPI/CLI are inbound adapters; persistence/provider/parser/telemetry are outbound adapters; and `app/bootstrap.py` is the composition root. Streamlit remains a separate HTTP-only presentation client.

## Consequences

Features can be tested behind ports and remain in one deployable system. Import contracts must prevent domain-to-adapter and UI-to-database coupling. Material future architecture changes require an ADR and synchronized diagrams/tests/docs. This is a target decision; the repository does not yet contain the implementation.
