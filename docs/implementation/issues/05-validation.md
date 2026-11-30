---
id: 05
status: closed
blocked_by: [04, 04c]
---
# Evaluation and test guide

The user will start and inspect the live stack.
Prepare the code and test aids for that manual work.
Leave SUBMISSION.md for a later task.

Build a small repeatable evaluation runner.
Separate deterministic policy checks from actual model results.
Keep expected labels outside model input.
Use meaningful cases from evals/cases.json where their proposed outcomes match the agreed stages.
Report skipped or unsupported cases.
Do not derive fake model answers from expected labels and call the result accuracy.
Keep optional real-model evaluation behind the guarded AgentRunner and PostgreSQL budget.
Do not run real model evaluation in this task.
The recorded Google provider check returned HTTP503.

Update startup and testing documentation.
Add a code map, Swagger examples, PostgreSQL table guide, and test checklist.
Describe direct triage, background capture, config/schema handoff, plan save/reject/approval, execution, and recovery.
Use exact targets and stored plan versions in examples.
State what each check proves and what remains unverified.
Keep sample-data checks distinct from live system checks.

Run tests and the offline evaluation against PostgreSQL.
Do not start the full stack, bootstrap sample state, or write to live Airflow.
Do not approve a plan for the user.
The user will perform startup, trace, callback, and approved recovery checks.

## Prepared result

The offline runner and manual guide are implemented.
See [the check record](../results/05-validation.md).
The user must perform the live checks in [the manual checklist](../../manual-testing.md).
`SUBMISSION.md` remains deferred.

## Merge result

Merged into `feature/pipeline-triage-agents`.
All 92 offline tests passed with local PostgreSQL.
The final offline evaluation passed nine policy cases and eight operational stage tests.
The report lists 32 unsupported cases.
The user will perform the live checks.
`SUBMISSION.md` remains deferred.

## Manual run update

The user checked service readiness, Swagger, the dashboard, Airflow, and PostgreSQL.
A later stack run showed 12 of 12 services healthy.
The first run had a resolver schema initialization error.
The chat does not confirm that the later run used the advisory-lock change.

The user sent `POST /triage` and inspected `model_calls`.
The provider returned HTTP 503 because of high demand.
The user has not seen a successful model assessment or a Phoenix trace.
The callback parser now ignores PostgreSQL's later `HINT:` label.
Two focused callback tests passed.

After this ticket closed, the app changed to call the model before policy overrides.
The app also added provider error logs, Phoenix startup configuration, and `requested_at`.
The four-file focused test run passed 36 tests.
The app containers and live database were not rebuilt after these changes.
Live model, trace, callback, and recovery checks remain open.
The missing `web_analytics_user_column` variable also remains open.
The dashboard poll interval and shared model budget settings also need a live check.
