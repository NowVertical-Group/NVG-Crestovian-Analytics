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

Live provider checks also require the permission in ticket 02b.
Other checks can run while that permission is pending.
