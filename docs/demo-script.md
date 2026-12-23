# 2–3 minute reviewer demo

## Before recording

- Start the local Compose stack using the README sequence; apply migration, seed synthetic records, and ingest `data/knowledge` once.
- Configure the UI with the synthetic Demo Guest A session and demo token. If using Gemini, confirm the provider key is in local `.env` and spend limits are set. The model-backed policy question needs a working provider; if unavailable, say so and show the deterministic tests instead.
- Use a fresh seeded DB or clear the demo conversation through a fresh local DB volume if old history makes the sequence confusing. Do not show `.env`, terminal environment dumps, or real data.
- Capture screenshots only from the actual running UI, after hiding browser credentials and checking that the visible session is synthetic. Suggested states: cited answer, exact menu result, order result, pending proposal, and handoff confirmation. There are no screenshots checked into this repository yet.

## Walkthrough (about 2½ minutes)

**0:00–0:20 — Frame the problem.** Explain that policy answers come from retrieved evidence, exact menu/order facts come from structured records, and the model cannot confirm a write.

**0:20–0:45 — Multilingual policy answer with citation.** Ask:

> खाने की एलर्जी होने पर ऑर्डर से पहले क्या करना चाहिए?

Point out the answer and its source citation. Explain briefly that retrieved text is evidence and cannot change tool permissions. If the model answer is unavailable, do not claim this live journey passed; show the retrieval/citation regression test or report the provider failure.

**0:45–1:05 — Exact structured menu lookup.** Ask:

> What is the exact price and allergen list for BOWL-001?

Show `Paneer Garden Bowl`, INR 129.00 (stored as 12900 minor units), and milk as the listed allergen. Clarify that exact values are returned by the structured menu tool, not generated from model memory. Do not give medical advice.

**1:05–1:20 — Owner-scoped order status.** Ask:

> Track order ORD-1001.

Show the synthetic `preparing` status. Do not switch to Demo Guest B or disclose `ORD-2001` in a public recording.

**1:20–1:55 — Proposal, then reject.** Ask for a reservation using a valid future date/time in the configured restaurant timezone, for example:

> Book a table for two on [choose a future date] at 6 pm.

Wait for the exact proposal card. Point to date, local time, timezone, party size, and expiry. Click **Reject** and show the “No reservation change was made” result. The system creates only a pending action before this click.

**1:55–2:25 — Proposal, then confirm.** Repeat with a valid available future slot. Review the card aloud, click **Confirm this exact action**, and show the generated synthetic reservation reference. Explain that the API rechecks ownership, expiry, idempotency, and capacity before committing.

**2:25–2:45 — Handoff and close.** Enter a short synthetic summary in the Human handoff form and click **Request human help**. Show its ticket reference/status. Close by stating that the demo is synthetic, English/Hindi support is limited, and hosted deployment is not deployed.

## Evidence discipline

- The full automated suite and CI evidence are linked in `docs/phase-9-report.md`; a test pass does not substitute for a live provider-backed chat.
- Use only the configured synthetic guest and fixture records. Hide the token, database URL/password, provider key, and private terminal output.
- If any step fails, state the failure and show the corresponding test/report only if it covers the same behavior. Do not edit screenshots or responses to imply a successful run.
