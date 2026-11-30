# Interview decisions

This guide explains the implemented MVP and its limits on 30 November 2026.
The [implementation brief](wayfinder/implementation-brief.md) records the agreed behavior.
The [implementation tracker](implementation/README.md) records completed work and open checks.

## Opening explanation

"The system separates a model recommendation from permission to change Airflow.
Two LlamaIndex agents investigate incidents through bounded evidence tools.
Triage recommends `retry`, `skip`, or `escalate`.
Resolution investigates live state and supplies an assessment for a recovery plan.
Python code builds the operations, checks approval, executes them, and checks recovery.
PostgreSQL preserves the evidence, plan version, approval, and exact operation result.
The current executable repair corrects the web analytics Variable and reruns only the selected failed tasks.
The offline checks passed, but the real model tool cycle and approved live recovery remain unverified."

## Scope and architecture

The [original assignment](../README.md) asks for autonomous routine recovery, two public endpoints, an evaluation, and future pipeline-type support.
The user selected two services, LlamaIndex, the dashboard, and approval for every remedial write.
The approval decision narrows the assignment's autonomy.
Investigation can proceed automatically, but this system cannot grant itself write permission.
See the [agent boundary decision](wayfinder/issues/agent-boundaries.md) and [action control decision](wayfinder/issues/action-controls.md).

```mermaid
flowchart TD
    A[Airflow task callbacks] -->|POST /events| T[Triage service and public FastAPI app]
    U[Reviewer and dashboard] --> T
    T --> P[(PostgreSQL incidents, queue, plans, approvals, operations, budget)]
    W[Python queue worker] <--> P
    W -->|Eligible investigation| T
    T --> TA[Triage FunctionAgent]
    TA --> E[Shared bounded evidence tools]
    TA -->|Background configuration or schema question over HTTP| R[Resolution service]
    T -->|Direct POST /resolve or Prepare plan| R
    R --> RA[Resolution FunctionAgent]
    RA --> E
    R --> B[Python AirflowAdapter plan builder]
    B --> P
    W -->|Approved stored plan| X[Python RecoveryExecutor]
    X --> F[Live Airflow and read-only schema evidence]
    E --> F
    TA --> PH[Local Phoenix traces]
    RA --> PH
```

See [service setup](../app/service.py), [public routes](../app/main.py), and [the private resolution route](../app/resolve_service.py).

## Two agents have different responsibilities

Triage assesses an event and recommends an action with evidence and uncertainty.
Resolution investigates live configuration, schema, and task state before plan preparation.
Each agent is a `FunctionAgent` with its own prompt and service Dockerfile.
This split gives each agent a smaller task and different tool permissions.
Two agents add deployment work, handoff latency, and shared-state requirements.
See [triage agent](../agents/triage_agent.py), [resolution agent](../agents/resolve_agent.py), [triage image](../Dockerfile.triage), and [resolution image](../Dockerfile.resolve).

Classification belongs in the structured assessment, rather than a third agent.
`record_assessment` is a typed tool with `return_direct=True`.
This prevents free text such as "Do not retry" from becoming an action through text matching.
The runner also checks that the referenced evidence was read.
The trade-off is stricter provider compatibility and a required tool cycle.
See [assessment validation](../app/agent_runtime.py) and [the final assessment tool](../agents/tools.py).

## Shared tools have role permissions

Both agents use `read_evidence`, `read_evidence_batch`, and `record_assessment`.
Triage can read catalog policy, history, prior attempts, logs, local source, and task state.
Resolution can also read the permitted live configuration and schema.
Python checks these permissions in addition to the tool schema.
Shared implementations keep limits, redaction, and evidence formats consistent.
The trade-off is that each change to the shared tools needs review for both roles.
See [shared tools](../agents/tools.py) and [agent interfaces](implementation/agent-interfaces.md).

Only background triage receives `ask_resolution_question`.
That tool calls the resolution agent through its private HTTP service for a specific configuration or schema question.
An unknown cause alone is not a permitted handoff condition.
A direct `POST /triage` request returns an assessment without delegation or a background job.
A retry-only recommendation uses the reviewer's **Prepare plan** request through `POST /resolve`.
Direct resolution also works without prior triage.
This keeps public assessment behavior predictable, but adds a human step for retry-only planning.
See [handoff tool](../agents/tools.py), [public routes](../app/main.py), and [dashboard requests](../app/static/dashboard.js).

## Python controls policy and executable plans

Known urgent rules run before model investigation.
The worker leaves routine attempts to Airflow while native retries remain.
An exhausted failure includes the captured prior attempts for that task and run.
Unknown attempt history remains `None`.
Earlier pipeline runs and queue delivery attempts remain separate data.
This avoids model calls for routine retries and preserves the reason that another recovery needs review.
The trade-off is a dependency on callback capture and current live state.
A receiver outage can lose a callback because no scheduled discovery fallback exists.
See [policy routing](../app/policy.py), [Airflow worker](../app/airflow_worker.py), and [callbacks](../airflow/dags/pipeline_callbacks.py).

The model recommends an action.
`AirflowAdapter.prepare_plan` selects executable operations and preconditions.
The adapter independently reads live task definitions, task states, logs, configuration, schema, and the clear preview.
Model reasoning cannot replace these checks.
The trade-off is less repair coverage than a general code-editing agent.
The current builder creates executable operations only for the verified web analytics Variable repair.
A retry recommendation alone does not establish an executable transient-failure recovery.
See [plan builder](../app/airflow.py) and [resolution runner](../app/agent_runtime.py).

## Approval covers one stored plan version

Every remedial write requires approval for the stored plan version and displayed operations.
The reviewer can use **Save for manual review** without execution or plan regeneration.
**Approve and execute** queues the stored plan through `POST /plans/{plan_id}/approve`.
Unused approval expires after 30 minutes.
Changed task state, configuration, or deployment preconditions can stop execution for fresh review.
This prevents the executor from changing the plan after approval.
The cost is slower recovery and a requirement for an available reviewer.
The local **Reviewer name** is an audit label, not verified identity.
The MVP has no login system.
See [approval code](../app/worker.py), [execution checks](../app/recovery.py), and [dashboard](../app/static/dashboard.js).

The permitted setting repair is `web_analytics_user_column=user_id` on `web_analytics`.
DAG changes and business-code changes require human review and a pull request.
Schema tools remain read-only.
This bounded scope permits independent repair validation before a rerun.
It excludes general DAG patching, database migrations, and automatic pull requests.
See [operation policy](../app/policy.py) and [repair validation](../app/recovery.py).

## Durable state prevents duplicate writes

PostgreSQL stores incidents, captured events, activity, jobs, plan versions, approvals, operation records, and budget reservations.
An operation record is stored before each external write.
Repeated approval and execution requests reuse the stored records.
Task locks span observed attempts and plan versions.
Setting locks protect the shared Variable.
These checks prevent duplicate local workers from changing the same resource at once.
The trade-off is transaction and reconciliation code plus a PostgreSQL dependency.
See [schema](../app/store.py), [durable commands and locks](../app/worker.py), and [executor](../app/recovery.py).

After a lost Airflow response, the executor reads live state before it considers another submission.
An unknown result keeps the resource lock and stops execution with `needs_review`.
The system does not claim exactly-once delivery to Airflow.
The Variable API has no compare-and-set operation, so an external writer can race the local precondition check.
Each action records its Airflow instance, DAG, run, task, mapped-task index, and observed attempt.
Mapped-task writes require manual handling because the supplied Airflow 2.9.3 clear API cannot select one mapped index.
See [target model](../app/models.py), [Airflow adapter](../app/airflow.py), and [operation reconciliation](../app/recovery.py).

## An accepted request does not prove recovery

The executor validates the repair before each selected task rerun.
Airflow keeps the deployed native retry settings.
The system permits one approved recovery rerun for that task instance.
A failed recovery escalates without another automatic clear.
Later checks inspect selected task states, DAG state, and available output evidence.
Zero output needs independent source-completeness evidence.
A successful task can still leave an external dashboard refresh unverified.
This prevents a transport success or log message from becoming a false recovery claim.
The trade-off is a later verification stage and unresolved cases when evidence is unavailable.
See [execution and verification](../app/recovery.py).

## The shared budget bounds model investigation

Both agents share the assignment's $3 limit for each UTC day.
PostgreSQL reserves the maximum call cost before each provider request.
Unknown usage keeps the reservation until the actual charge is known.
Missing pricing or insufficient budget blocks the request.
Each agent has at most four model requests, eight evidence reads, and 120 seconds for an incident.
These limits contain repeated investigation and remain effective across service restarts.
The trade-off is early escalation when the budget or evidence limit is exhausted.
The configured Gemma price is zero, but zero reserved dollars does not establish zero token usage.
See [request limits and pricing](../app/agent_runtime.py) and [budget reservations](../app/worker.py).

## Evidence and local infrastructure have explicit limits

Tools read bounded log segments and attach evidence references, source names, and observation times.
Tools use local DAG source for code context.
It does not prove the deployed source version.
GitHub history remains optional and disabled in this checkpoint.
Local Phoenix traces link both agents and their tools through the incident ID.
Manual spans use redacted data instead of an automatic raw-body exporter.
The user limited Phoenix traces to agent investigations, evidence tools, and model requests on 30 November 2026.
Both HTTP services disable FastAPI request spans so health checks and dashboard requests do not enter Phoenix.
Provider keys and Airflow credentials remain outside model context, stored evidence, and dashboard data.
The trade-off is incomplete older logs and a need for targeted follow-up reads.
See [tools](../agents/tools.py), [redaction](../app/redaction.py), and [trace configuration](../app/observability.py).

The canonical local deployment uses Docker Compose for both services, one worker, Airflow, PostgreSQL, and Phoenix.
The existing PostgreSQL volume preserves the incident fleet.
The environment helper preserves existing settings.
The log-volume permission step precedes Airflow initialization.
Readiness dependencies delay the worker until its services are available.
The scheduler waits for triage readiness before callbacks can start.
The trade-off is more containers than a single-process proof of concept.
Configuration and image checks do not establish full-stack startup success.
See [Compose](../airflow/docker-compose.yml), [environment helper](../scripts/setup_local_env.py), and [Make targets](../Makefile).

## A new pipeline type needs real policy and adapter work

The registries currently support `batch_etl`, `api_ingest`, and `report_export` through the Airflow adapter.
This separates type rules from transport and common investigation flow.
A generic retry rule would be unsafe for a stream checkpoint or replay.
`stream_consumer` needs its own policy, evidence, target semantics, adapter, and recovery checks.
No stream replay or checkpoint behavior is implemented.
See [policy registry](../app/policy.py) and [backend registry](../app/service.py).

## Web analytics example and evidence status

The source defines `extract_raw_events`, `aggregate_metrics`, and `write_summary` in that order.
Aggregation reads `web_analytics_user_column`, with `user_uuid` as its default.
The proposed repair applies only after live evidence establishes the wrong value and the `user_id` schema column.
The intended workflow preserves successful extraction, repairs the Variable, and reruns aggregation plus summary after approval.
Verification then checks the tasks, the DAG, and the available output.
See [the DAG](../airflow/dags/web_analytics.py) and [plan construction](../app/airflow.py).

No recorded live check establishes this repair as executed.
The DAG prints a dashboard notification message but has no external dashboard refresh check.

The evaluation design separates triage, a plan awaiting approval, approved execution, and recovery checks.
Expected answers must remain outside model input.
Unit tests and HTTP substitutes check deterministic behavior, not real model quality.
The recorded combined offline suite passed 88 tests with PostgreSQL and external service substitutes.
The recorded Google check returned HTTP 503 before an evidence result or typed final assessment.
The real provider tool cycle remains unverified.
Full-stack startup, live callback delivery, and approved live recovery remain user-run checks.
See [runtime results](implementation/results/02b-runtime.md), [evaluation cases](../evals/cases.json), and [validation ticket](implementation/issues/05-validation.md).
