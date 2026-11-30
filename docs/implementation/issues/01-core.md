---
id: 01
status: closed
blocked_by: []
---
# Core state and policy

Implement shared typed contracts, PostgreSQL records, and policy checks.
Keep existing required endpoint fields compatible.
Add the exact action target and attempt history fields.
Keep model output, proposed operations, and execution results separate.

Provide durable incidents, events, activity, jobs, plans, approvals, operation records, resource locks, and model budget records.
Use PostgreSQL transactions for duplicate suppression and queue claims.
Keep application tables in a separate schema.
Reserve model call costs before provider requests.
Hold reservations when usage is unknown.
Share the $3 UTC budget between services.

Provide public worker commands for event intake and approval.
Test their storage behavior through these commands.
Implement native retry routing and policy classes for current pipeline types.
Unknown pipeline types must escalate.
Use event-time history and preserve unknown attempt history.
Keep operation and approval primitives available to the execution worker.

Document the public Python interfaces for the next tickets.
Do not implement agent modules, Airflow HTTP calls, or the dashboard in this ticket.

## Implementation result

The branch `codex/mvp-core` implements the core contracts and worker commands.
The integration branch `codex/agent-mvp` contains the core implementation.
See [Core Python interfaces](../core-interfaces.md) for the public contracts.

The verification used PostgreSQL in `airflow-postgres-1` on 30 November 2026.
Each test used a separate application schema.
The tests removed their schemas after completion.
The command `.venv/bin/pytest tests/test_worker.py tests/test_budget.py tests/test_triage.py -q` passed 40 tests.
The checks cover event intake, prior attempt history, duplicate delivery, queue claims, restart recovery, stored plans, approval expiry, operation locks, setting scope, credential removal, and the shared model budget.
The concurrency checks used real PostgreSQL transactions.
The test suite also passed the existing triage checks.

The integration checks passed on 30 November 2026.
The command `UV_CACHE_DIR=/private/tmp/nvg-uv-cache uv sync` completed.
The command `UV_CACHE_DIR=/private/tmp/nvg-uv-cache uv run pytest tests/test_worker.py tests/test_budget.py tests/test_triage.py -q` passed 40 tests.
The tests used local PostgreSQL and separate application schemas.
The tests removed their schemas after completion.
The checks reported deprecation warnings for the asynchronous fixture loop scope and the Starlette test client.

This ticket did not run a model provider check or an Airflow remedial write.
The Airflow worker must check live state before event routing and operation submission.
The documentation does not claim full ASD-STE100 conformity.
The official FAQ and Issue 9 PDF returned HTTP 403 during this task.
A complete vocabulary and rule review could not run.
