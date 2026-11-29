# MVP implementation brief

Prepared on 30 November 2026.

The user authorized implementation on 30 November 2026.
The linked decision tickets contain the design record.
Use the stated defaults for the first implementation.
Track code work in [the implementation tracker](../implementation/README.md).

## Selected design

The system has two LlamaIndex agents in separate services.
The triage agent recommends an action from the available evidence.
The resolution agent investigates live state, prepares a plan, and checks recovery.
Python code controls policy checks, approval, execution, and budget checks.

The existing FastAPI app remains the public entry point.
It hosts `/triage` and the dashboard.
It forwards `/resolve` to the resolution service.
Each agent service has its own Dockerfile.
One worker handles queued investigation and execution work.

See [Select agent boundaries and workflow ownership](issues/agent-boundaries.md).

## Current event flow

1. Airflow task callbacks record each captured failed attempt in PostgreSQL.
2. The worker checks current task state and known policy.
3. Native retries remain under Airflow control. Routine retry events do not call `/triage`.
4. An exhausted failure enters the background incident workflow with its prior attempt history.
5. Triage records `retry`, `skip`, or `escalate` with evidence and uncertainty.
6. A specific configuration or schema question can invoke the resolution service through a LlamaIndex tool over HTTP.
7. A retry-only recommendation uses the dashboard's human request to prepare a plan through `/resolve`.
8. The reviewer saves the plan for manual handling or approves its supported operations for execution.
9. The worker checks the approved plan and records each write before it contacts Airflow.
10. Resolution records the observed action result and recovery checks.

Known urgent policy escalations run in code before native retry exhaustion when required.
A direct public `/triage` request returns only the assessment.
The background workflow uses the same assessment logic with delegation enabled.
It does not rely on the public assessment-only route to perform delegation.
A direct `/resolve` request works without a prior triage result.

See [Define incident entry and degraded-output coverage](issues/incident-entry.md) and [Define endpoint contracts and incident identity](issues/endpoint-contracts.md).

## Targets and history

Every action identifies the Airflow instance, run, task, mapped-task index, and observed attempt.
The dashboard shows that identity with the plan.
The existing short DAG and task request is accepted only when it resolves to one target.
An ambiguous target escalates without a write.

Triage and resolution receive prior attempts for the affected task and run.
Earlier pipeline runs remain separate context.
Queue delivery attempts remain separate processing data.
Unknown history is not represented as zero retries.
An essential evidence gap prevents an executable plan.

Existing required API fields remain compatible.
The new target and status fields are additive.
Exact field names and storage columns are engineering details for implementation.

## Plans, approval, and execution

The dashboard offers **Save for manual review** and **Approve and execute**.
Saving preserves the current triage result, plan, version, target, and evidence references.
Saving does not regenerate the plan or queue execution.

**Settings** contains **Reviewer name**.
The browser remembers the name for future approvals.
Each approval stores its own copy of the name, approval time, and plan version.
A later name change does not alter past approvals.
The local MVP has no login system.
The entered name is an audit label, not verified identity.
The public app is available only on the local machine.

`POST /plans/{plan_id}/approve` records approval and queues the stored plan.
One approval covers all displayed operations and the exact selected task set.
Unused approval expires after 30 minutes.
Unexpected changes that invalidate the plan require fresh approval.
Repeated approval requests return the existing state.

Only permitted live Airflow settings and task reruns are executable in this MVP.
Code changes and pull requests remain for a human.
Database schema checks remain read-only.
After a manual code fix, a new plan must check the deployed state before a rerun.

An approved recovery can rerun the selected tasks after a verified repair or confirmed upstream recovery.
Airflow keeps its native retry settings.
If that recovery also fails, the system escalates without another automatic reset.
Successful tasks outside the approved set remain unchanged.

After a lost Airflow response, the worker checks whether the operation took effect.
If the result remains unknown, execution stops with **Needs review**.
The worker does not blindly repeat the request.
Each operation has a persistent record shared by duplicate requests and restarted workers.
Only one operation can change the same task instance at a time, including operations from different plan versions.
Only one operation can change a shared setting at a time.
Its current value must match the old value recorded in the approved plan.

If a repair fails validation, the worker stops before rerunning tasks.
It does not make an unlisted rollback or another unapproved change.

See [Define action policy and recovery verification](issues/action-controls.md).

## Evidence and reports

Tools read bounded logs, catalog policy, run history, attempt history, task state, local DAG source, permitted settings, and table schema.
GitHub history is optional.
No automatic GitHub write is included.
Credentials are excluded from model input, traces, and dashboard evidence.

Unexplained zero output escalates when the live setup cannot independently establish that all source data arrived.
An existing deadline policy can still determine the result.
Tests for confirmed inactivity and recovered late data use clearly identified sample inputs.
They do not establish a live source integration.

Recovery checks use task states, DAG state, and available output evidence.
A printed dashboard message does not prove that an external dashboard refreshed.
An accepted rerun request does not prove recovery.

See [Select evidence tools and source requirements](issues/evidence-tools.md).

## Budget and investigation defaults

Both agents share a $3 budget for each UTC day.
PostgreSQL reserves maximum call cost before a model request.
Unknown usage keeps its reservation until the charge can be established.
Formatting calls and provider retries use the same limit.
Missing pricing or insufficient known budget blocks further model calls.

The proposed initial limits are four model requests and eight evidence-tool calls per agent for one incident.
The proposed investigation timeout is 120 seconds per agent.
These limits include any final output-formatting call.
They do not stop an approved Airflow task or its native retries.
Limit exhaustion returns the collected evidence and escalates the unresolved incident.
Limits remain configurable.

The model and provider remain configurable through the existing environment settings.
Before integration, test the configured model's tool request, tool result, and validated final decision with the selected LlamaIndex version.
Do not enable an incompatible model by changing a metadata flag alone.
Do not silently switch to another model or price tier.

See [Define cost limits and incident state storage](issues/cost-state-observation.md) and [the model facts](../../research/runtime-model-facts.md).

## Pipeline types

Keep each pipeline type's rules in a separate policy class.
Keep its system-specific reads and actions in a backend adapter.
The workflow selects these components using `pipeline_type`.
Each type supplies its evidence requirements, replay rules, allowed operations, and recovery checks.
The common investigation flow remains the same.
Unknown types escalate without writes.
Adding `stream_consumer` later requires its own policy and adapter.
Its actual replay and checkpoint behavior is outside this MVP.

## Completion checks

The evaluation runner separates these stages:

- Triage recommendation.
- Plan awaiting approval.
- Approved execution.
- Recovery check.

Tests cover native retry routing, prior attempt context, ambiguous targets, saved plans, expired approvals, changed state, duplicate requests, worker restarts, lost responses, and concurrent budget requests.
The runner reports model behavior separately from deterministic policy checks.
It keeps expected answers outside model input.

Live Airflow checks cover the supplied scenarios and the approved web analytics configuration repair.
That repair check includes the affected downstream task and preserves successful extraction.
The dashboard must show live activity, saved plans, approval state, and execution results.
Phoenix must link both agents' calls and tools to the incident.
`SUBMISSION.md` must describe the implemented behavior and remaining limits.

Sample-data tests, provider checks, live Airflow checks, and untested features must be reported separately.
