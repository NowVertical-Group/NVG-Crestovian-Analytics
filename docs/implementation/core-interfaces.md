# Core Python interfaces

The application uses the PostgreSQL schema `pipeline_app`.
Set `DATABASE_URL` and `DATABASE_SCHEMA` for another database or schema.
Call `Store.initialize()` before the first request.
Pass the `Store` object to `Worker`.
Each command uses a new PostgreSQL transaction.

## Targets and evidence

`ActionTarget` identifies `airflow_instance`, `dag_id`, `run_id`, `task_id`, `map_index`, and `observed_try_number`.
`map_index=-1` identifies an unmapped task.
`observed_try_number=0` preserves an unstarted downstream task observation.
`task_key()` excludes the observed attempt.
This key protects the same task across attempts and plan versions.
Mapped task writes require manual handling with the supplied Airflow API.

`PipelineEvent` keeps the existing request fields.
It adds `target` and `attempt_history`.
Unknown `retry_count` and `attempt_history` are `None`.
`AttemptRecord` contains `try_number`, `state`, `observed_at`, and `evidence_refs`.
The event history contains attempts for the affected task and run.
Queue delivery attempts are separate data.

`TaskSnapshot` contains `target`, `state`, `native_retry_pending`, `retries_remaining`, and `observed_at`.
The Airflow worker must read current state before it routes a callback event.
A callback can arrive before Airflow saves its final task state.
The Airflow worker must defer that event until the current state is known.

## Worker commands

- `intake_event(event, snapshot=None, enqueue=True)` stores an event and returns its incident.
  Use `enqueue=False` for assessment-only intake.
- `open_incident(target)` records a direct resolution request without a failure event.
- `get_incident(incident_id)` returns the incident, events, activity, plans, and operations.
- `list_incidents(limit=100)` returns recent incidents.
- `update_incident(incident_id, status, **details)` stores status and redacted details.
- `record_activity(incident_id, document)` stores a redacted activity record.
- `claim_job(worker_id, lease_seconds=60, now=None)` claims one job.
- `finish_job(job_id, worker_id, delivery_attempts, status='completed')` completes the current claim.

A job has `job_id`, `incident_id`, `kind`, `document`, `delivery_attempts`, and `lease_until`.
The job kind is `investigate` or `execute`.
An execution job document has `plan_id` and `version`.
A lease permits job recovery after a worker stops.
A lease does not permit a repeat of an uncertain operation.

## Plans and approval

`RecoveryPlan` contains `plan_id`, `incident_id`, `version`, `pipeline_type`, `target`, `action`, `proposed_action`, `status`, `executable`, `reasoning`, `operations`, `evidence_refs`, `missing_evidence`, `triage`, `recovery_basis`, and `attempt_history`.
The default `action` is `escalate`.
The default `status` is `pending_approval`.
A rerun requires `recovery_basis='verified_repair'` or `recovery_basis='upstream_recovered'`.
All operations must identify the same Airflow instance, DAG, and run as the plan.

`PlanOperation` contains `operation_id`, `kind`, `target`, and `description`.
The supported kinds are `rerun_task`, `set_variable`, and `manual`.
A task rerun requires `expected_state`.
A setting change requires `setting_key`, `setting_exists`, and `new_value`.
An existing setting also requires `expected_value`.
An absent setting uses `setting_exists=False` and `expected_value=None`.
`manual` operations cannot execute.

- `create_plan(plan)` stores an immutable plan version.
- `get_plan(plan_id, version=None)` returns `{'plan': ..., 'approval': ...}`.
- `save_plan(plan_id, version)` saves the stored plan without an execution job.
- `reject_plan(plan_id, version)` rejects a version before approval.
- `approve_plan(plan_id, version, reviewer_name, now=None)` records approval and queues the stored plan.

Approval covers all stored operations and the selected task set.
Unused approval expires after 30 minutes.
Repeated approval requests return the first approval.
A new plan version requires a new approval.
`ConflictError` reports a stale version, invalid operation, or conflicting command.
`KeyError` reports a missing record.

## Operation records

- `begin_operation(plan_id, version, operation_id, now=None)` records the operation before an external write.
- `finish_operation(operation_key, status, result)` records the exact observed result.
- `get_operation(operation_key)` reads the durable operation record.
- `prior_recovery(target)` reads previous rerun records for the same task instance.

`begin_operation` returns `{'submit': bool, 'operation': ...}`.
Only `submit=True` permits a new external request.
An existing record returns `submit=False`.
The caller must reconcile that record against Airflow.
The result status is `succeeded`, `failed`, or `unknown`.
An unknown result keeps the resource lock.
Only reconciliation can release that lock.
A prior submitted, unknown, or successful rerun prevents another automatic clear for that task instance.

The adapter must check current task and setting preconditions before `begin_operation`.
It must validate a repair before it begins a task rerun.
It must compare the exact selected task set with the Airflow clear preview.
It must stop if an operation result remains unknown.

## Shared model budget

- `reserve_model_call(call_id, incident_id, agent, maximum_cost, now=None)` reserves a maximum dollar amount.
- `settle_model_call(call_id, actual_cost=None, usage=None)` records a known charge or retains an unknown charge.
- `model_budget(now=None)` returns the UTC day, committed amount, and available amount.

Use `Decimal` for cost amounts.
The maximum cost must include all permitted input and output tokens.
Missing pricing blocks a reservation.
Each provider request needs a unique `call_id`.
Formatting requests and provider retries also need reservations.
A repeated `call_id` reuses its reservation.
The result has `new_reservation=False` for that call.
Do not send another provider request for that result.
Unknown usage keeps the complete reservation.
Both agents share the fixed `$3.00` UTC daily limit.
`BudgetExceeded` blocks a call before the provider request.

## Policy and credentials

`get_policy(pipeline_type)` selects the policy class.
Unknown types cannot execute.
`urgent_reason(event)` checks the known urgent prohibitions.
`operation_error(operation)` checks the permitted operation scope.
`plan_error(plan)` checks the complete proposed plan.
Approval and operation submission also check the stored incident events.
A model proposal cannot override an urgent prohibition.

The permitted setting is `web_analytics_user_column` on `web_analytics`.
The permitted new value is `user_id`.
The adapter must establish the live old value or its confirmed absence.
The adapter must use server configuration for its Airflow URL and credentials.
`ResolveRequest` accepts the legacy connection fields.
`ResolveRequest.model_dump()` excludes those fields.
Stored evidence removes credential fields and configured credential values.
Token counts remain available for cost records.
