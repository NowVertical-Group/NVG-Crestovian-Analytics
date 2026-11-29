---
id: 01
status: open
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
