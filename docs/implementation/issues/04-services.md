---
id: 04
status: implemented_pending_merge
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

The service routes and worker are implemented.
All 80 tests passed with PostgreSQL and external service substitutes.
The actual-service browser check passed with an isolated PostgreSQL schema.
No live recovery was approved or executed.
See [the service interfaces](../service-interfaces.md) for the route contract and remaining checks.
