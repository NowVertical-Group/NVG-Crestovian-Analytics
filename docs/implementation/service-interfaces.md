# Service interfaces

`app.main:app` is the public FastAPI application.
`app.resolve_service:app` is the private resolution application.
`python -m app.worker_main` starts one queue worker.
Each application uses the same PostgreSQL schema.
Each HTTP application initializes the schema at startup.

Both HTTP applications expose `GET /health` and `GET /ready`.
The health route checks the process.
The readiness route checks the application schema.
Neither route requires Airflow DAG evidence.

## Public routes

| Route | Result |
| --- | --- |
| `GET /` | Recovery dashboard |
| `POST /triage` | Stored assessment without a background job |
| `POST /events` | Durable callback capture and worker eligibility check |
| `POST /resolve` | HTTP request to the private resolution service |
| `GET /incidents` | Recent incident records |
| `GET /incidents/{incident_id}` | One incident with model usage |
| `GET /budget` | Shared UTC daily budget |
| `GET /plans/{plan_id}?version=1` | Stored plan and approval |
| `POST /plans/{plan_id}/save` | Save the specified version without execution |
| `POST /plans/{plan_id}/reject` | Reject the specified version before approval |
| `POST /plans/{plan_id}/approve` | Approve the stored version and queue it once |

Save and rejection requests contain `version`.
Approval requests also contain `reviewer_name`.
A rejected version cannot receive approval.
A new operation requires an approved or executing plan.
An unused approval expires after 30 minutes.
Successful reconciliation can restore execution after an uncertain operation becomes known.
It does not create a new approval.

The public assessment route records failed and degraded events without a background job.
The callback route can queue an eligible investigation.
Neither route changes the stored event to control the queue.

## Investigation and resolution

The worker sends an incident ID to `POST /internal/incidents/{incident_id}/investigate`.
This route accepts only a local or private client address.
The route loads the stored event and prior attempts.
The route calls the triage runner with `background=True`.
The worker does not create an agent.
The HTTP timeout is 135 seconds.
The worker lease is 180 seconds.

`TRIAGE_SERVICE_URL` defaults to `http://127.0.0.1:8000`.
The worker also permits the private host `triage` on port 8000.
`RESOLUTION_SERVICE_URL` defaults to `http://127.0.0.1:8001`.
The resolution client also permits the private host `resolver` on port 8001.
Both clients reject redirects.

The private `POST /resolve` route accepts a direct request without earlier triage.
A short request must identify one live target.
An incident request must match the stored target and observed attempt.
Stored triage and attempt history take precedence over supplied copies.
A direct request creates an incident without a false failure event.
The resolution runner calls the adapter once to prepare the plan.
The route stores that plan before it returns a decision.
An executable plan returns `action=escalate`, `proposed_action=retry`, and `status=pending_approval`.
A non-executable plan returns `status=needs_review`.
A non-executable plan retains independently checked proposals and missing evidence.
Saving that plan records the save without changing `needs_review`.

The service selects a backend through its `pipeline_type` registry.
The three supported types use the Airflow adapter.
An unknown type has no execution backend.
No stream replay or checkpoint behavior is implemented.

## Live history and usage

An exact target uses live Airflow run history.
The history excludes completions after the event time.
An event without an exact target uses explicitly marked sample history.
Live web freshness policy runs after diagnosis.
A freshness escalation preserves the diagnosis and resolution handoff.
A future schedule does not establish completion or source completeness.

Incident reads include `model_calls` and `agent_usage`.
The dashboard distinguishes known token counts from unknown usage.
The dashboard links to local Phoenix and displays the incident ID as the session ID.
The Phoenix session deep-link path is not verified.

## Checks

All 80 tests passed with PostgreSQL and external service substitutes.
The HTTP checks include the background configuration and schema handoff.
The browser check used the actual FastAPI application and an isolated PostgreSQL schema.
The browser check covered known usage, unknown usage, manual save, and rejection.
It did not approve or execute a live recovery.
The temporary screenshot is `/private/tmp/services-dashboard-check.png`.

Ticket 02b controls production provider activation.
Ticket 04c controls the local deployment.
Ticket 05 controls live callback and approved recovery checks.

The official ASD-STE100 Issue 9 PDF and FAQ returned HTTP 403 during this work.
A full vocabulary and rule review was not performed.
