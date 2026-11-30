---
id: 05
status: open
blocked_by: [04, 04c]
---
# Evaluation and local checks

Add an evaluation runner for triage, pending plans, approved execution, and recovery checks.
Report deterministic checks separately from model behavior.
Keep expected answers outside model input.
Use the existing sample cases where they match the agreed behavior.
Label sample source evidence as test data.
Do not claim a live source-completeness check for zero reports.

Run the full test suite with PostgreSQL transaction checks.
Run the configured model smoke check.
Run live Airflow checks for the supplied scenarios.
Check the approved web configuration repair and exact downstream task rerun.
Preserve successful extraction.
Check the live dashboard and Phoenix incident traces.
Record failed or unavailable external checks.

Complete SUBMISSION.md with implemented architecture, ambiguity rules, stop conditions, cost controls, evaluation results, deployment, and limits.
Add clear local testing instructions.
Do not claim that a printed notification proves external dashboard freshness.

Ticket 02b records the approved runtime data and Google destination.
The bounded provider check returned HTTP 503.
Complete live provider compatibility remains unverified.
See [the runtime check record](../results/02b-runtime.md) before further provider checks.
