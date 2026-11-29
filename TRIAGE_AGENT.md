# Triage agent discussion log

Last updated on 29 November 2026.

This file records our design discussion and agreed decisions. It also records open questions and implementation gaps. Use it to explain the project scope in interviews.

## Current scope

The first version will handle failed task attempts. This includes attempts that Airflow will retry.

The first version will not detect degraded output from successful runs. For example, `report_export` can return zero reports and still succeed. We can add output checks after the failure flow works. That extension remains optional.

The current request model accepts `failed`, `succeeded`, and `degraded`. Our scope decision applies to the planned automatic event flow. We have not changed the request model.

## Agreed decisions

We agreed these decisions on 29 November 2026. The runtime changes remain to be implemented.

| Decision | Reason | Implementation effect |
| --- | --- | --- |
| Handle failed tasks only for the first version. | Keep the first version small enough to build and verify. | Do not add successful-run output checks yet. |
| Capture retry events and final-failure events. Apply rules before an LLM call. | Detect urgent failures before retries finish. Avoid model calls for routine transient failures. | Check policy and current task state. Send eligible urgent cases or final failures to the LLM. |
| Use callbacks only for this proof of concept. | Limit the event-capture work in the first version. | Do not add the proposed 60-second recovery check. |
| Enforce the corruption no-retry policy in the task. | The revenue pipeline prohibits retries for confirmed source-data corruption. | Change the task failure behavior so Airflow does not schedule another native retry for that condition. |
| Use PostgreSQL for the event queue. | PostgreSQL already runs in the local environment. The user can inspect queue rows with SQL. | Use a separate application table and one worker. Do not add a broker service for this version. |

A captured retry event does not authorize an extra retry. Airflow can already have a retry scheduled. The agent must check the current task state before it requests an action.

## Discussion record

### What the starter code does

`POST /triage` accepts an event and returns `retry`, `skip`, or `escalate` with a reason. It uses local pipeline metadata and run history. It makes one LLM request. It does not apply the decision to Airflow.

The existing callers are manual commands and tests. The DAGs do not call `/triage`. A task failure does not currently start triage.

`POST /resolve` raises `NotImplementedError`. The assignment requires us to implement live investigation and action. The two endpoints do not currently call each other.

See [the routes](app/main.py), [the triage function](app/triage.py), and [the assignment](README.md).

### Why task events matter

We first discussed queueing an event when a DAG run completes. Task events give us earlier information about a failure.

In Airflow 2.9.3, task failure handling selects `on_retry_callback` when another retry is available. It selects `on_failure_callback` for a final or forced failure. A DAG callback reports the run outcome. It does not report each failed attempt.

See [Airflow task failure handling](https://airflow.apache.org/docs/apache-airflow/2.9.3/_modules/airflow/models/taskinstance.html#TaskInstance.fetch_handle_failure_context).

### What counts as an error

The event source must distinguish task state from log text. A log message alone does not establish a failed task.

This repository includes upstream timeouts, an upstream outage, a deprecated API, source-data corruption, and an invalid SQL column setting. Airflow also handles task timeouts and worker failures. There is no universal application `error_code` in the task instance API schema. We must obtain a code from application evidence or leave it unknown.

See [the DAGs](airflow/dags/) and [the sourced Airflow findings](research/airflow-triage-triggers.md).

### Why corruption needs a task change

`revenue_daily` currently raises an ordinary `Exception` for corruption. Its DAG permits three retries. Its policy prohibits those retries.

A returned `escalate` decision does not stop Airflow's native retries. We agreed to enforce the policy in the task. `AirflowFailException` is a possible implementation because it bypasses remaining retries. We have not made that change.

See [the task](airflow/dags/revenue_daily.py) and [Airflow special exceptions](https://airflow.apache.org/docs/apache-airflow/2.9.3/core-concepts/tasks.html#special-exceptions).

## Earlier event flow proposal

This section records an earlier proposal. See [the implementation brief](docs/wayfinder/implementation-brief.md) for the current public and background entry points.

1. A task callback captures a retry event or a final-failure event.
2. The callback inserts the event into a PostgreSQL application table.
3. A worker reads the event and checks whether it has already processed it.
4. The worker checks pipeline policy and current Airflow state.
5. The worker calls `POST /triage` when the rules require model assessment.
6. The worker stores the decision and its evidence.
7. A separate resolution step checks whether an action is permitted before it uses `POST /resolve`.

The callback should store a short event. It should not wait for an LLM response. Event identity must include the Airflow instance, DAG run, task, mapped-task index, and actual attempt. The final schema remains open.

## Queue choice and discussion

We considered RabbitMQ after the initial PostgreSQL proposal. The user then asked us to favor simplicity and ease of debugging. We selected PostgreSQL for this proof of concept.

RabbitMQ supports message delivery and acknowledgements. It also adds a broker service to the local environment. The current workload does not require that extra service. See [RabbitMQ acknowledgements](https://www.rabbitmq.com/docs/confirms).

PostgreSQL lets us inspect pending events, failed processing attempts, and stored results with SQL. This fits the user's existing experience. We still need application logic for job claims and recovery after a worker failure.

### Smallest proposed queue

Use one application table in the existing PostgreSQL service. Keep it separate from Airflow's metadata tables. Each row needs the event identity, payload, processing state, claim expiry time, processing attempt count, result, and last error.

The proposed processing states are `pending`, `processing`, `done`, and `failed`.

1. The callback inserts a `pending` row. A unique event key rejects duplicate event inserts.
2. One worker claims a row in a short transaction. It sets `processing` and a claim expiry time before it commits.
3. The worker checks rules and calls `/triage` when needed. It does not keep a database transaction open during an LLM call.
4. The worker stores the result and sets `done`. Processing failures have a retry limit. Rows that reach that limit remain `failed` for review.
5. A restarted worker can reclaim an expired claim. It must check stored results and current Airflow state before it repeats work.

PostgreSQL supports `FOR UPDATE SKIP LOCKED` for consumers of a queue table. This can prevent workers from waiting on the same locked row. It does not guarantee that an event or an external action runs only once. See [PostgreSQL 15 row locking](https://www.postgresql.org/docs/15/sql-select.html#SQL-FOR-UPDATE-SHARE).

The worker checks the queue for work. It does not scan Airflow for missed failures. This preserves the agreed callbacks-only scope.

The claim duration, processing retry limit, and final table schema remain open. RabbitMQ remains a future option if broker-managed delivery becomes a requirement.

## Known limits and open questions

- A missed callback or failed database insert can leave a failure unprocessed. We have not selected a durable fallback for that failure.
- Manual task-state changes through the Airflow UI or CLI do not invoke these callbacks. See [callback limits](https://airflow.apache.org/docs/apache-airflow/2.9.3/administration-and-deployment/logging-monitoring/callbacks.html).
- The PostgreSQL queue still needs implementation. We must select its claim duration and processing retry limit.
- We must define event identity, duplicate handling, and retry-count conversion.
- We must define the handoff between triage, human approval, and resolution.
- Successful runs with missing, stale, or incorrect output remain outside this version.

See [the requirements](REQUIREMENTS.md) for the other requested capabilities. See [the evaluation specifications](evals/README.md) for proposed checks.

## Interview explanation

"I scoped the first version to failed task attempts. I plan to capture retry events and final failures through Airflow callbacks. Rules will check pipeline policy and current task state before an LLM call. This limits model cost and avoids duplicate retry requests.

"I excluded degraded output from successful runs to keep the first version small. For example, zero reports can still produce an Airflow success state. That case needs an output check. I plan to verify the failure flow first. I can add output checks if time permits.

"I selected a PostgreSQL queue because PostgreSQL already runs in the environment. I can inspect events and processing state with SQL. RabbitMQ would add another service. I still need to implement duplicate handling and recovery after a worker failure.

"The starter code returns triage recommendations. Automatic event delivery and live resolution still need implementation. The current design uses callbacks only, so it can miss events. I would explain that limit rather than claim complete failure coverage."

## Future updates

Add each agreed decision with its date and reason. Keep proposals separate from agreed decisions. Update implementation status after a code change and its checks.

## Later design changes

On 30 November 2026, the user required every distinct in-scope error event to reach `POST /triage`.
This replaces the earlier proposal to remove routine events in the worker before that endpoint.
Policy and current-state checks still precede an LLM call.
Those checks now belong inside the triage path.
Record the resulting decision for every captured event.

The exact meaning of every error remains under discussion.
See [Define incident entry and degraded-output coverage](docs/wayfinder/issues/incident-entry.md).
The callbacks-only scope cannot guarantee capture of every Airflow error record.

## Latest retry-aware routing decision

On 30 November 2026, the user clarified that the capture scope is every failed task attempt.
This includes attempts that Airflow can retry.
Store each captured failed attempt in PostgreSQL.

Handle failures with native retries remaining through deterministic code.
Do not call `POST /triage` for those routine retry events.
Call the endpoint after native retries are exhausted.
Check current state before dispatch.
Record the reason when an event does not require a triage request.

This supersedes the earlier same-day requirement to route every captured error to the endpoint.
The earlier PostgreSQL queue and callbacks-only decisions remain applicable.
Known corruption and urgent deadline policies still require deterministic escalation.
The system must not wait for retry exhaustion before recording such an escalation.

See [the current event-routing decision](docs/wayfinder/issues/incident-entry.md).

## Prior attempts in triage context

After native retry exhaustion, triage must know that the failure already had earlier retry attempts.
The final error must arrive with the available prior attempt history.
See [the context requirement](docs/wayfinder/issues/endpoint-contracts.md) for the canonical record.
See [the resolution agent record](RESOLVE_AGENT.md) for the related resolution decisions and open questions.
