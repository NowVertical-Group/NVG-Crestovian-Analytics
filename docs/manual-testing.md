# Check the running system

Start the stack with `make run` from the repository root.
For an existing stack, first follow [Preserve an existing stack](local-testing.md#preserve-an-existing-stack).
Wait for `make run` to finish before you start these checks.
Use [the local test guide](local-testing.md) for setup and startup checks.
Use [the code map](code-map.md) to find each implementation file.
These steps require a running stack.
The user performs these steps.
Ticket 05 did not start the stack or perform these checks.

## Prepare the terminal

Run these commands from the repository root.

Check that the public service is ready.

```sh
curl --fail http://127.0.0.1:8000/ready
```

List the running services.

```sh
docker compose --env-file .env -f airflow/docker-compose.yml ps
```

Follow the logs during a callback or recovery check.

```sh
docker compose --env-file .env -f airflow/docker-compose.yml logs --follow airflow-scheduler triage worker
```

Stop log following with Ctrl+C.
This does not stop the services.

## Check readiness and API access

1. Run `curl --fail http://127.0.0.1:8000/ready`.
2. Confirm that the response is `{"status":"ready"}`.
3. Open [the public Swagger UI](http://127.0.0.1:8000/docs).
4. Open [the public OpenAPI document](http://127.0.0.1:8000/openapi.json).
5. Open [the dashboard](http://127.0.0.1:8000).
6. Open [Airflow](http://127.0.0.1:8080).
7. Open [Phoenix](http://127.0.0.1:6006).

The `/health` route checks the HTTP service.
The `/ready` route also checks application PostgreSQL access.
Neither route proves that the model provider is available.
Neither route proves that Airflow has parsed the six DAGs.
The private resolver uses `http://resolver:8001` inside Compose.
Compose does not publish port `8001` on the host.
Use public `/resolve` for manual requests.

## Check direct triage

In Swagger, select `POST /triage`.
Use **Try it out**.
Use this sample body.

```json
{
	"event_id": "manual-policy-check-001",
	"pipeline_id": "pl_revenue_daily",
	"pipeline_type": "batch_etl",
	"timestamp": "2026-11-30T03:02:00Z",
	"status": "failed",
	"error_code": "CHECKSUM_MISMATCH",
	"retry_count": 0
}
```

Expect `action=escalate` with a corruption reason.
Open `GET /incidents/{incident_id}` with the returned ID.
Confirm that the triage result is stored.
Check `model_calls` for the triage request and its `requested_at` value.
Check the call status and provider HTTP status.
Treat a provider error as a failed model call, even when the API returns an escalation.
Confirm that `plans` and `operations` are empty.
This check uses a synthetic event.
The Python policy can override the model assessment.
The request does not read live evidence.
A direct `/triage` request does not queue background investigation or resolution.

## Check callback capture and investigation

Use an existing failed Airflow task for this check.
Obtain separate authorization before you create a new test failure.

1. Read the task's DAG ID, run ID, task ID, mapped index, and observed attempt in Airflow.
2. Find the matching callback event in the dashboard.
3. Compare all target fields with Airflow.
4. Check the prior attempts for that task and run.
5. Confirm that earlier pipeline runs remain separate history.
6. Confirm that an `up_for_retry` task remains under Airflow control.
7. Confirm that a routine native retry does not request a model assessment.
8. For an exhausted failure, inspect the queued investigation and its result.
9. For a configuration or schema question, inspect the triage tool call to the private resolver.

Use the log command in **Prepare the terminal** while you inspect the event.
Check for callback delivery warnings if the event does not appear.
The callback catches delivery errors so they do not replace the task's failure or retry result.
Do not use `make airflow-bootstrap` to create a failure on an existing stack.

Urgent policy can escalate before native retries finish.
Escalation does not cancel Airflow's native retry.
The worker calls the private investigation route through the public service.
The background agent can ask a specific configuration or schema question.
The direct public triage route cannot use that handoff.

## Prepare an exact recovery plan

Use **Prepare recovery plan** on the matching dashboard incident.
Alternatively, use public `POST /resolve` in Swagger.
Replace the sample target with the exact observed target.
Replace the sample incident ID with the stored incident ID.
For direct resolution without prior triage, omit `incident_id`.

```json
{
	"dag_id": "web_analytics",
	"task_id": "aggregate_metrics",
	"incident_id": "COPY_STORED_INCIDENT_ID",
	"target": {
		"airflow_instance": "local",
		"dag_id": "web_analytics",
		"run_id": "COPY_EXACT_AIRFLOW_RUN_ID",
		"task_id": "aggregate_metrics",
		"map_index": -1,
		"observed_try_number": 4
	}
}
```

Do not assume that the observed attempt is `4`.
Use the actual value.
The short DAG and task form requires one unambiguous target.
An ambiguous request must produce a conflict without a write.
A valid plan response contains `plan_id` and `plan_version`.
Read `GET /plans/{plan_id}?version={plan_version}`.
Check the target, evidence, missing evidence, and operations.
An executable plan has `status=pending_approval`.
The response still has `action=escalate` until approval.
`proposed_action=retry` is a recommendation.
A provider failure can leave a nonexecutable plan with `status=needs_review`.

For the web configuration repair, check these conditions.

- The plan compares `web_analytics_user_column` with `public.web_events`.
- The plan records the old setting value or its absence.
- The new value matches the observed schema column `user_id`.
- The plan selects `aggregate_metrics` and the affected `write_summary` task in the same run.
- The plan preserves the successful `extract_raw_events` task.
- The plan checks deployed task definitions and native retry settings.

Schema reads are read-only.
A code change or pull request requires manual work.
The agent cannot approve its own plan.

## Save, reject, or approve a stored version

For **Save for manual review**, use the dashboard button.
The equivalent route is `POST /plans/{plan_id}/save`.
Use the returned version in the request body.

```json
{
	"version": 1
}
```

Confirm that saving preserves the same plan and version.
Confirm that saving queues no execution.
For rejection, use `POST /plans/{plan_id}/reject` with the same version body.
Confirm that a rejected version cannot execute.
A new plan version requires a new review.

Only the human reviewer performs the approval step.
In **Settings**, enter **Reviewer name**.
Review all operations before you select **Approve and execute**.
The equivalent route is `POST /plans/{plan_id}/approve`.
Use the actual stored version and the reviewer's label.

```json
{
	"version": 1,
	"reviewer_name": "YOUR_REVIEWER_NAME"
}
```

Confirm that repeated approval returns the stored approval.
Confirm that a later reviewer-name change does not alter the old approval.
An unused approval expires after 30 minutes.
A changed target or precondition requires fresh review.
Do not change database rows to simulate approval.

## Check execution and recovery

1. Inspect the operation records for the approved plan version.
2. Confirm that each record identifies its exact target and result.
3. Confirm that the setting repair finishes before the selected task reruns.
4. Confirm that no successful task outside the approved set changes.
5. After a lost response, inspect reconciliation before any further request.
6. If an operation remains unknown, confirm that the incident has **Needs review**.
7. Check the selected task states and DAG run state after execution.
8. Inspect the recorded output evidence.
9. Confirm that native retries stay under Airflow control during recovery.
10. If recovery fails, confirm that the system escalates without another automatic reset.

An accepted task-clear request does not prove recovery.
`verifying` means that recovery is still pending.
`verification_status=task_recovery_observed` records the observed task recovery.
It does not establish that an external dashboard refreshed.
Unexplained zero output requires review.
The system has no independent live source-completeness integration.

## Check PostgreSQL and traces

Read the application table list with this command.

```sh
docker compose --env-file .env -f airflow/docker-compose.yml exec -T postgres \
	sh -c 'psql -U "$POSTGRES_USER" -d airflow -c "SELECT table_name FROM information_schema.tables WHERE table_schema = '\''pipeline_app'\'' ORDER BY table_name;"'
```

Use the configured schema name if it differs from `pipeline_app`.
Use [the table guide](code-map.md#postgresql-tables) to inspect the incident.
Compare `plans`, `approvals`, and `operations` with the API response.
Inspect `jobs` for worker leases and repeated delivery.
Inspect `model_calls` and `budget_days` for reservations and actual usage.
A `requested_at` value records when the application reserved the provider request.
Existing model call rows keep a null value because their exact request time was not stored.
Use the provider HTTP status to check whether the call succeeded.
A missing usage value is unknown.
It is not zero token use.

In Phoenix, select the `pipeline-triage` project.
Find the incident ID in the trace session.
Check both agents' model calls, evidence tools, and resolution communication.
Compare the trace with the incident activity.
Check that credentials are absent from evidence, model input, traces, and dashboard data.

## Record the manual result

Record the date, commit, incident ID, plan ID, and plan version.
Record the exact Airflow target.
Record the observed result for each check.
Keep these result groups separate.

| Result group | Required distinction |
| --- | --- |
| Sample-data tests | Deterministic checks and substituted external responses. |
| Real model checks | Actual provider calls, tool results, final assessment, usage, and failures. |
| Live evidence checks | Airflow reads, callback delivery, schema reads, and trace links. |
| Approved execution | Human approval, exact operations, and reconciliation. |
| Recovery | Task state, DAG state, output evidence, and remaining uncertainty. |

The recorded Google check returned HTTP 503.
A live model tool cycle remains unverified.
Full-stack readiness, live callbacks, Phoenix links, and approved recovery remain pending for this task.
`SUBMISSION.md` remains deferred.
