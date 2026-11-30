---
id: 04
status: closed
blocked_by: [02, 03, 04a]
---
# Services and dashboard

Connect the two agents, store, adapter, and worker.
Keep `uvicorn app.main:app` as the public entry point.
Serve the dashboard and POST /triage there.
Forward POST /resolve to the separate private resolution service.
Support direct resolution without a prior triage.
Keep one worker and one shared application PostgreSQL schema.
Ticket 04c supplies Dockerfiles, Compose configuration, and local run commands.

Implement event intake, incident reads, plan preparation, plan saves, rejection, and approval routes.
POST /plans/{plan_id}/approve must queue the stored plan once.
Return action=escalate and status=pending_approval before any approved retry.
Include proposed_action separately.

Show live incidents, activity, evidence, attempt history, agent handoffs, plans, approvals, and recovery results.
Add Settings and Reviewer name.
Remember the name in the browser.
Store its current value with each approval.
Provide Save for manual review without changing or executing the plan.
Provide Prepare recovery plan for a retry-only recommendation.
Provide Approve and execute only for supported operations.

Keep output readable, accessible, and free of credentials.
Use HTTP tests and a browser check.
Coordinate service commands and environment names with ticket 04c.

## Implementation check

The service routes and worker are merged into `codex/agent-mvp`.
All 80 combined tests passed with PostgreSQL and external service substitutes.
The command used the existing `.env` and the frozen lockfile.
The background handoff test uses a distinct synthetic database password.
This keeps local credential redaction separate from sample source names.
The service branch browser check used the actual FastAPI application and an isolated PostgreSQL schema.
The browser check covered known usage, unknown usage, manual save, and rejection.
Model and Airflow checks used external service substitutes.
JavaScript syntax, Python compilation, and whitespace checks passed.
No live recovery was approved or executed.
Tickets 02b and 05 control provider activation and live checks.
See [the service interfaces](../service-interfaces.md) for the route contract and remaining checks.
