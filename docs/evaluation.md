# Phase 7 evaluation summary

## Latest run

Run `make evaluate` after applying migrations, seeding the synthetic database, and ingesting `data/knowledge/`. The command reads `data/eval/phase7-v1.json` and writes timestamped JSON and CSV files under `reports/`.

| Field | Result |
|---|---|
| Dataset version | `phase7-v1` |
| Dataset cases | 60 |
| Run timestamp (UTC) | Fill from generated JSON report |
| Provider / model | N/A for this retrieval and deterministic-routing harness |
| Embedding model | Read from the JSON report |
| Token usage / cost | N/A; no LLM is called; embedding provider usage is not exposed |
| Hardware / runtime | Record OS, CPU, Python version, and whether cold or warm model cache |

## Metrics and denominators

- **Recall@K:** positive retrieval cases with at least one expected chunk among top K divided by all cases with non-empty `relevant_chunk_ids`. Negative/no-answer cases are excluded from the denominator and must abstain in application tests.
- **Intent route accuracy:** exact deterministic router intent matches divided by cases with `expected_intent`.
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
- The offline harness does not measure model-generated answer quality, live provider latency, tool argument accuracy, or task completion. Those values remain N/A rather than inferred.
- Latency is hardware-, cache-, database-, and load-dependent. The report includes sample count; p95 from a small sample remains unstable.
- The request middleware's total duration is a single request observation; no service-level objective is claimed.
- Email redaction is not a general PII detector. Avoid logging arbitrary text and do not treat redaction as permission to collect it.
- PostgreSQL transaction guarantees require the integration suite against the supported PostgreSQL/pgvector service.

## Generated report

After running `make evaluate`, copy the JSON report's exact metric values, denominators, sample counts, environment, and timestamp here. Do not hand-edit measured values or lower thresholds without documenting the quality trade-off.
