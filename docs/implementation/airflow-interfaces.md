# Airflow interfaces

`AirflowAdapter` uses server configuration for its URL and credentials.
Request connection fields do not change the configured connection.
Set `AIRFLOW_INSTANCE`, `AIRFLOW_URL`, `AIRFLOW_USER`, and `AIRFLOW_PASSWORD` on the server.
Set `SCHEMA_DATABASE_URL` for the trusted schema reader.
The schema reader permits only `public.web_events`.

## Evidence

`resolve_target(request)` returns one `ActionTarget`.
An exact target must match the current attempt.
A short target must identify one failed task in one failed run.
An incomplete collection prevents target selection.

`snapshot(target)` returns a `TaskSnapshot`.
`task_instances(target)` returns the complete bounded task set for the run.
`task_definitions(target)` reads deployed dependencies and native retry settings.
`read_logs(target)` returns the last 16,000 characters for the selected attempt.
The adapter stops a log response above 65,536 bytes.
An oversized response produces unavailable evidence.
`variable(key)` preserves absence and the effective default separately.
`schema_columns()` returns column names and types without connection details.
`output_evidence(target)` reads the task return value through XCom.
An output value does not establish source completeness or an external dashboard refresh.

`inspect(kind, target, *, as_of=None, options=None)` is asynchronous.
The kinds are `logs`, `task_state`, `configuration`, and `schema`.
The result contains `source`, `observed_at`, `data`, and `available`.
The log `data` contains `segments`.
Each segment has `task_id`, `try_number`, `lines`, `cursor`, and `next_cursor`.
The cursor counts lines backwards from the end of the bounded log.
The `source_truncated` field identifies older bytes outside the bounded log.
The log options permit at most three tasks and three attempts per request.
The options permit three, five, or seven lines per segment.
The complete evidence envelope remains below 4,000 characters.
An omitted segment does not advance its cursor.
The `task_state` data contains `snapshot`, `task_instances`, `run`, and `task_definitions`.
Unavailable evidence has `available=False` and `missing_evidence`.

## Plans

`prepare_plan(request, incident_id, assessment=None, attempt_history=None)` is synchronous.
It returns a `RecoveryPlan`.
Call this method through `asyncio.to_thread` from an asynchronous service.
The assessment supplies a recommendation and a reason.
Python code selects operations, state preconditions, and the recovery basis.
Only the verified web analytics Variable repair has executable operations.
Other repairs require manual handling until independent verification exists.
A direct resolution request does not require earlier triage.

The web analytics plan creates the absent Variable or changes its known value.
It selects `aggregate_metrics` and `write_summary` in the same run.
It preserves successful `extract_raw_events`.
A live clear preview must match the exact selected task set.
Mapped task writes require manual handling.
The Airflow 2.9.3 HTTP clear schema cannot select a mapped index.

## Execution

`RecoveryExecutor(worker, adapter).execute(plan_id, version)` uses the stored plan and approval.
It records each operation before submission.
It checks stable resource locks before each live precondition check.
It validates the repair before each task clear.
Each task operation clears its exact approved task.
The complete selected set is checked before the first write.
The plan stores deployed task definitions and preserved task snapshots in `preconditions`.
Execution compares the deployed retry and dependency settings with those definitions.
Execution checks the preserved successful extraction before each write.
The Airflow Variable API has no compare-and-set operation.
An external writer can change a Variable after the local precondition check.
An uncertain result stops execution with `needs_review`.
A repeated operation is reconciled without another submission.
`verify(plan_id, version)` checks later task and run states.
Accepted submission does not establish recovery.

`AirflowWorker(worker, adapter, investigator=None)` processes captured events and queued jobs.
`capture(event)` stores the event before delayed eligibility checks.
`run_once(worker_id)` claims at most one job.
A callback can precede the Airflow state commit.
The worker defers that event until the live state changes.
Native retry events do not call the investigator.
The investigator receives the event and stored incident.
The incident contains captured same-run attempt history.

## Capture limits

All six DAGs use failure and retry callbacks.
The callback sends bounded identity, state, attempt, and exception data to `/events`.
Set `PIPELINE_EVENTS_URL` to the complete receiver URL.
The callback sends `prev_attempted_tries` as the observed attempt.
It does not send the complete Airflow context.
The final `report_export` task has one output callback.
Zero uploaded reports produce a degraded event with unknown source completeness.
A receiver outage can lose a callback.
There is no scheduled discovery fallback.
A delayed check processes an event already captured by the receiver.

The official ASD-STE100 Issue 9 files returned HTTP 403 during this work.
A full vocabulary and rule review was not performed.
