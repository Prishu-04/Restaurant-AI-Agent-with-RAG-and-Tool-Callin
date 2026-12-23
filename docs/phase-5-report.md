# Phase 5 — Provider abstraction and bounded orchestration

## Implemented scope

- Added provider-neutral message, tool declaration, call, result, response, protocol, and safe provider-failure contracts.
- Added a Gemini adapter using the Google Gen AI Python SDK Interactions API, with manual tool dispatch so application validation remains authoritative.
- Added an Ollama HTTP adapter that calls `/api/show` and refuses to operate unless the selected model advertises the `tools` capability.
- Added deterministic English/Hindi intent routing for menu knowledge and lookup, order status, reservation lookup/availability/proposals/cancellation, handoff, greetings, and unsupported requests.
- Added a versioned system prompt for language matching, evidence grounding, identifier/status preservation, and proposal-only writes.
- Added bounded tool turns, whole-request timeout, context size checks, allow-listed dispatch, provider-safe errors, timezone-aware reservation parsing, and redacted structured traces.
- Added sufficient-evidence-only RAG answers. The response is withheld when evidence is insufficient or any citation does not identify returned evidence metadata.
- Wired provider/model and orchestration bounds through settings, `.env.example`, Docker Compose, and the application container. No public conversation endpoint or final Streamlit conversation flow was added.

## Safety and behavior

The model sees only tools selected by the deterministic intent router. Every call is checked against that set and then passed to the Phase 4 strict registry with server-authenticated context. Proposal tools remain the only model-visible reservation writes; confirmation remains exclusively in the existing authenticated API workflow.

Reservation creation requires a party size, date, and time. Explicit relative dates are resolved against the configured IANA timezone; the application supplies the resulting UTC timestamp to the proposal tool. Missing or unrecognized details trigger clarification. This intentionally does not infer ambiguous natural-language dates or times.

Knowledge text is included only after retrieval marks evidence sufficient. Chunk UUID markers are validated against returned evidence, and source name, section, page, and score in response citation metadata come from those same evidence objects. Logs record metadata and IDs, not user messages, provider payloads, or retrieved text.

## Tests

`tests/unit/application/test_restaurant_agent.py` uses a deterministic fake provider and covers English/Hindi greetings, valid evidence citations, weak-evidence abstention, invalid-citation abstention, proposal-only reservation behavior and server-resolved UTC time, rejection of an unregistered confirmation call, provider failures, and timezone conversion/missing reservation details.

`tests/unit/adapters/test_ollama_provider.py` uses an HTTPX mock transport to verify capability negotiation precedes chat and that a model without `tools` is rejected.

The full local suite passed: **60 passed, 8 skipped**. The eight skips are PostgreSQL/pgvector integration tests. `lint-imports` passed all three contracts, `uv lock --check` passed, Ruff passed, and Ruff format reported all 112 Python files already formatted. Live Gemini and Ollama calls are not part of deterministic tests.

## Prompt and provider operations

The prompt version is `restaurant-agent-v1` in `app/application/agent/prompt.py`. Prompt changes should increment that identifier and be reviewed with the grounding, language, malformed-tool, and proposal safety tests. `LLM_PROVIDER` selects `gemini` or `ollama`; Gemini requires `GEMINI_API_KEY`, while Ollama requires a reachable local endpoint and a model whose `/api/show` response includes `tools`. Tool turns, request deadline, and total context characters are controlled by `AGENT_MAX_TOOL_TURNS`, `AGENT_TIMEOUT_SECONDS`, and `AGENT_MAX_CONTEXT_CHARS`.

## Limitations

- No public conversation route or Streamlit conversation UX is part of this phase.
- Natural-language reservation parsing is deliberately narrow and asks for clarification when it cannot resolve all required fields.
- Provider adapters have deterministic contract coverage through the fake provider; external provider credentials and service availability are not required or verified by the unit suite.
