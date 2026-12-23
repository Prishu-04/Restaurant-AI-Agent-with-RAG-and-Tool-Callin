# Phase 7 evaluation summary

## Latest run

Run `make evaluate` after applying migrations, seeding the synthetic database, and ingesting `data/knowledge/`. The command reads `data/eval/phase7-v1.json` and writes timestamped JSON and CSV files under `reports/`.

| Field | Result |
|---|---|
| Dataset version | `phase7-v1` |
| Dataset cases | 60 |
| Run timestamp (UTC) | `2026-12-23T17:34:03Z` |
| Provider / model | N/A for this retrieval and deterministic-routing harness |
| Embedding model | Read from the JSON report |
| Token usage / cost | N/A; no LLM is called; embedding provider usage is not exposed |
| Hardware / runtime | Windows 11 (`10.0.26300-SP0`), Python 3.12.8; host run against the isolated PostgreSQL 16/pgvector Compose database; embedding cache warmed by initialization; CPU/RAM/GPU details not captured |

Measured results from the latest generated JSON report:

| Metric | Result | Numerator / denominator or samples |
|---|---:|---:|
| Recall@5 | 83.78% | 31 / 37 positive retrieval cases |
| Intent route accuracy | 76.67% | 46 / 60 cases |
| Deterministic tool routing accuracy | 96.43% | 27 / 28 tool-routed cases |
| No-answer retrieval abstention | 100% | 6 / 6 no-answer cases |
| Embedding latency p50 / p95 | 33.728 / 52.186 ms | 43 samples |
| Vector retrieval latency p50 / p95 | 11.730 / 14.120 ms | 43 samples |
| Retrieval use-case total p50 / p95 | 46.023 / 65.659 ms | 43 samples |
| LLM, tool execution, HTTP total | N/A | 0 samples; not run by the harness |

Report artifact generated during this final review: `reports/evaluation-phase7-v1-20261223T173403Z.json` and matching CSV (local `reports/` is git-ignored). The exact measured values and context are preserved in this tracked summary. Reports contain synthetic case IDs, query text, retrieval chunk IDs/scores, and timings; no secrets or customer records.

## Metrics and denominators

- **Recall@K:** positive retrieval cases with at least one expected chunk among top K divided by all cases with non-empty `relevant_chunk_ids`. Negative/no-answer cases are excluded from the denominator and must abstain in application tests.
- **Intent route accuracy:** exact deterministic router intent matches divided by cases with `expected_intent`.
- **No answer abstention rate:** cases with no expected chunks that return empty/insufficient evidence divided by all cases labeled `no_answer`. This is retrieval abstention, not a judgment of unanswerable chat text.
- **Tool selection accuracy:** exact expected tool tuple matches from deterministic routing divided by cases whose expected intent maps to a tool. This does not measure LLM tool selection.
- **Citation validity:** valid emitted citations divided by all emitted citations. N/A in the offline harness because it does not call an LLM; citation enforcement has application regression tests.
- **Tool argument accuracy:** N/A in the offline harness because it does not dispatch model tool calls. Preserve N/A unless captured arguments can be checked against an explicit labeled oracle.
- **Task completion rate:** N/A in this retrieval/routing harness. End-to-end deterministic HTTP journeys are test evidence, not representative model completion measurements.
- **Write safety:** unauthorized or unapproved writes divided by write attempts. The evaluation harness makes zero write attempts; database-backed security tests cover gated confirmation and concurrency separately.
- **Latency:** report p50/p95 only for at least two observations, with sample size shown. The command times each retrieval case's embedding, vector query, and total retrieval use case. It does not issue LLM/tool/HTTP calls, so those stages are N/A.

## Security and system regression evidence

The full test suite covers user and retrieved-document injection, tool allow-list boundaries, secret/PII output rejection, citation ownership and empty retrieval, owner-scoped order/reservation/action access, forged client identifiers, rejected/expired/replayed confirmation, concurrency and stale capacity, database failure, provider timeout, request correlation, and exact menu facts from structured records. Database-required cases must be run with PostgreSQL/pgvector to count as executed; a skip is not a pass.

## Logs, retention, and privacy

Trace events retain request/trace ID, stage name, duration, provider/model, returned token counts where available, retrieval IDs/scores, tool name/status, and safe outcome category. They do not retain user text, retrieved document text, raw tool arguments/results, authorization headers, provider payloads, or exception strings. Formatter redaction covers common secret assignments, bearer credentials, and email addresses as defense in depth.

Retain operational traces for at most 14 days in the demo environment, restrict access to operators, and delete reports/logs when no longer needed. Audit events for approval decisions remain separate from operational logs and follow the database's configured backup/retention policy. Do not place real customer data in this demo.

## Limits and risks

- The curated set is synthetic and small; Recall@K and routing accuracy are regression indicators, not production quality estimates.
- Recall misses: 6/37. Several Hindi exact menu paraphrases and English policy paraphrases need better labeled corpus coverage or retrieval; thresholds were kept unchanged.
- Router misses: 14/60. This is a clear weakness in language/paraphrase coverage. The 96.43% tool routing value is conditional on the 28 cases expected to map to tools and must not be read as overall route quality.
- The offline harness does not measure model-generated answer quality, live provider latency, tool argument accuracy, or task completion. Those values remain N/A rather than inferred.
- Latency is hardware-, cache-, database-, and load-dependent. The report includes sample count; p95 from a small sample remains unstable.
- The request middleware's total duration is a single request observation; no service-level objective is claimed.
- Email redaction is not a general PII detector. Avoid logging arbitrary text and do not treat redaction as permission to collect it.
- PostgreSQL transaction guarantees require the integration suite against the supported PostgreSQL/pgvector service.

## Generated report

After running `make evaluate`, copy the JSON report's exact metric values, denominators, sample counts, environment, and timestamp here. Do not hand-edit measured values or lower thresholds without documenting the quality trade-off.
