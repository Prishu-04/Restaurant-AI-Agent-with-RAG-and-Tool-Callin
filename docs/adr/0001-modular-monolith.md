# ADR 0001: Clean/Hexagonal Modular Monolith

- **Status:** Accepted in Phase 0
- **Date:** 2026-12-23

## Context

The MVP needs independently testable restaurant rules, replaceable infrastructure and model providers, and a reproducible local demo. Microservices would add deployment and operational complexity without measured scale or team-boundary need.

## Decision

Build one deployable Python application as a modular monolith using Clean/Hexagonal Architecture. Domain is framework-independent; application use cases depend on domain and application-owned ports; FastAPI/CLI are inbound adapters; persistence/provider/parser/telemetry are outbound adapters; and `app/bootstrap.py` is the composition root. Streamlit remains a separate HTTP-only presentation client.

## Consequences

Features are tested behind ports and remain in one deployable API application. Implemented dependency contracts are in `pyproject.toml`; UI and route boundaries are also checked by `tests/architecture/test_import_boundaries.py`. The implementation evidence and accepted limits are recorded in `docs/architecture.md` and `docs/phase-9-report.md`. Material future architecture changes require an ADR and synchronized diagrams/tests/docs.
