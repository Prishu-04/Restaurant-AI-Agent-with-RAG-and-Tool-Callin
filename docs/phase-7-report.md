# Phase 7 — Evaluation, security, observability, performance

## Delivered

- Added the versioned 60-case English/Hindi evaluation set at `data/eval/phase7-v1.json`.
- Added `make evaluate`, producing timestamped JSON and CSV under `reports/`, with explicit denominators, provider/token/cost N/A fields, and latency sample counts.
- Added structured stage timings for embedding, retrieval, LLM calls, tools, and HTTP requests. Correlation ID is carried as request and trace ID through request context. Trace fields are allow-listed; content and raw arguments/results are omitted.
- Added output rejection for common credential/email patterns, bearer and assignment redaction, and tests for user/document injection, tool boundaries, citation ownership, and log redaction.
- Added exact structured menu/order evidence tests, owner/forged-ID checks, action replay/guessing checks, stale-capacity checks, and a DB concurrency regression that cleans its writes.
- Added focused mypy checking, security regressions, and architecture tests to CI with format/lint/import contracts and full test suite.
- Added retention guidance and metric definitions in `docs/evaluation.md`.

## Measured evaluation

Latest final-review report: `reports/evaluation-phase7-v1-20261223T173403Z.json` (CSV with same stem). Dataset version `phase7-v1`, 60 cases, Top K = 5, embedding model `sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2`, Windows 11 (`10.0.26300-SP0`), Python 3.12.8, warm local model cache; CPU/RAM/GPU details were not captured.

| Metric | Result | Sample |
|---|---:|---:|
| Recall@5 | 83.78% | 31/37 positive retrieval cases |
| Intent route accuracy | 76.67% | 46/60 |
| Deterministic tool routing | 96.43% | 27/28 tool-routed cases |
| No-answer retrieval abstention | 100% | 6/6 |
| Embedding p50 / p95 | 33.728 / 52.186 ms | 43 |
| Retrieval p50 / p95 | 11.730 / 14.120 ms | 43 |
| Retrieval use-case p50 / p95 | 46.023 / 65.659 ms | 43 |
| LLM, tool execution, full HTTP request | N/A | 0 observations in offline evaluation |

Citation validity, model tool argument accuracy, task completion, tokens, and cost are N/A in this harness. It runs retrieval and the deterministic intent router; it does not make LLM calls. Security tests cover citation validation and no-write outcomes separately. Evaluation write counters are zero because it performs no write operations.

The score is not hidden behind threshold changes: retrieval missed 6/37 positive cases and routing missed 14/60. The limitations and denominator details are in `docs/evaluation.md`.

## Verification

- Full suite with PostgreSQL/pgvector available: **87 passed**, one upstream Starlette deprecation warning. Final Phase 9 pre-documentation-edit run: 87 passed in 24.66 seconds. A subsequent run after the final README-only edit was blocked by Docker Desktop's read-only container storage; see `docs/phase-9-report.md`.
- Security, ownership, write-safety, stale-capacity, replay, and concurrency integration subset: **8 passed**.
- Ruff check/format, lock consistency, import-linter contracts: passed.
- Mypy passed for the six changed Phase 7 modules using `--follow-imports=skip --ignore-missing-imports`. Whole-app mypy currently reports 38 pre-existing issues in unrelated modules; the Phase 7 gate is intentionally scoped and does not claim whole-app typing compliance.
- CI runs formatting, lint, scoped mypy, import contracts, security regressions, architecture checks, full suite, then evaluation.

## Database and reproducibility notes

The host PostgreSQL 16/pgvector container was healthy. The repository API container could not be used for CLI evaluation in this environment: its image entry point reported `exec format error`, and the image Python environment had incompatible `typing_extensions` on an Alembic invocation. Evaluation therefore ran from the locked host `.venv` against the local PostgreSQL container. `make` is not installed in this Windows environment; the tested recipe is `python -m uv run python scripts/evaluate_phase7.py`. On systems with GNU Make, `make evaluate` invokes that same command.

To reproduce: start PostgreSQL with pgvector, set `DATABASE_URL` and `TEST_DATABASE_URL`, apply migrations, run the idempotent seed and ingestion commands, then `make evaluate` (or the recipe above). Reports contain synthetic case content and IDs only.

## Remaining risks

- Evaluation is synthetic and small; its metrics are regression evidence, not production estimates.
- Full HTTP conversation, live model, actual tool argument, and completion measurements remain unobserved and are explicitly N/A.
- Existing whole-app typing issues remain outside this phase's scoped type-check gate.
- Email/bearer/credential redaction is defense in depth, not general PII detection. The primary control is to avoid logging content.
- PostgreSQL concurrency tests passed locally, but hardware and load differ from deployment.
