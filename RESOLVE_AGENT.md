# Resolution agent design record

Last updated on 30 November 2026.

This file explains the current resolution agent design.
It distinguishes agreed decisions, assignment requirements, and implementation proposals.
The linked wayfinder tickets contain the full decision records.
The runtime changes remain to be implemented.

## Decision index

| Decision | Reason and source |
| --- | --- |
| Use a resolution agent in a separate service with its own Dockerfile. | The agents have different responsibilities. See [Select agent boundaries and workflow ownership](docs/wayfinder/issues/agent-boundaries.md). |
| Use LlamaIndex for the agents. | The user selected LlamaIndex. See [Select agent boundaries and workflow ownership](docs/wayfinder/issues/agent-boundaries.md). |
| Give resolution ownership of live checks, repair plans, approved execution, and recovery verification. | Triage provides the initial recommendation. See [Select agent boundaries and workflow ownership](docs/wayfinder/issues/agent-boundaries.md). |
| Keep the existing app as the public entry point. Forward `POST /resolve` to the resolution service. | This preserves the assignment's public routes and launch command. See [Define endpoint contracts and incident identity](docs/wayfinder/issues/endpoint-contracts.md). |
| Permit background delegation through a LlamaIndex tool that calls the resolution service over HTTP. | The agents run in separate services. See [Define endpoint contracts and incident identity](docs/wayfinder/issues/endpoint-contracts.md). |
| Use configuration checks and schema checks as automatic investigation-delegation conditions. | Each delegation must identify a specific unresolved question. See [Define endpoint contracts and incident identity](docs/wayfinder/issues/endpoint-contracts.md). |
| Require human approval for every remedial write. | The user selected this control. See [Define action policy and recovery verification](docs/wayfinder/issues/action-controls.md). |
| Report pending approval separately from the proposed action. | A proposed retry must not appear to have occurred. See [Define endpoint contracts and incident identity](docs/wayfinder/issues/endpoint-contracts.md). |
| Use local source and configuration first. Keep GitHub history optional. | These sources support the initial investigation. See [Select evidence tools and source requirements](docs/wayfinder/issues/evidence-tools.md). |
| Give triage the prior attempt history after native retry exhaustion. | Earlier retries are evidence for the next decision. See [Define endpoint contracts and incident identity](docs/wayfinder/issues/endpoint-contracts.md). |
| Identify the exact Airflow instance, run, task, mapped-task index, and observed attempt for an action. | The human reviewer must see the affected execution. See [Define endpoint contracts and incident identity](docs/wayfinder/issues/endpoint-contracts.md). |
| Use a human dashboard request for retry-only plan preparation. | Planning is distinct from execution approval. See [Define endpoint contracts and incident identity](docs/wayfinder/issues/endpoint-contracts.md). |
| Approval queues the stored plan through `POST /plans/{plan_id}/approve`. | The worker resumes the approved version. See [Define action policy and recovery verification](docs/wayfinder/issues/action-controls.md). |
| One approval covers the complete displayed plan and selected task set. | Unused approval expires after 30 minutes. Invalidating changes require fresh approval. See [Define action policy and recovery verification](docs/wayfinder/issues/action-controls.md). |
| Permit one approved recovery rerun after a verified repair or confirmed upstream recovery. | Airflow keeps its native retry settings. A failed recovery escalates without another automatic reset. See [Define action policy and recovery verification](docs/wayfinder/issues/action-controls.md). |
| Share one $3 UTC-day model budget across both agents. | PostgreSQL reservations precede model calls and remain held when usage is unknown. See [Define cost limits and incident state storage](docs/wayfinder/issues/cost-state-observation.md). |
| Check Airflow after a lost response before another write. Stop if the result remains unknown. | The system must not start the same recovery twice. See [Define action policy and recovery verification](docs/wayfinder/issues/action-controls.md). |
| Let the reviewer save the triage result and plan without execution. | The reviewer can use that record for manual investigation or code review. See [Define endpoint contracts and incident identity](docs/wayfinder/issues/endpoint-contracts.md). |
| Escalate unexplained live zero-output cases when no independent source check exists. | Keep tests with sample source data separate from live system checks. See [Select evidence tools and source requirements](docs/wayfinder/issues/evidence-tools.md). |
| Apply only approved live Airflow settings and task reruns in the MVP. | Save code changes for human review and pull requests. See [Define action policy and recovery verification](docs/wayfinder/issues/action-controls.md). |
| Keep the local reviewer's name under **Settings** and reuse it for future approvals. | Each approval keeps its own recorded name, time, and plan version. See [Define action policy and recovery verification](docs/wayfinder/issues/action-controls.md). |

## Relationship to triage

Triage assesses a pipeline event and recommends `retry`, `skip`, or `escalate`.
Resolution checks the live system before it proposes a recovery plan.
New evidence can change the initial recommendation.

A direct `POST /triage` request returns only the assessment.
The full background incident workflow can delegate a configuration or schema question to resolution.
The delegation includes the triage recommendation and its supporting evidence.

Direct `POST /resolve` requests remain an assignment requirement.
They must work without a previous triage request.
The public app forwards those requests without asking the triage model to select a route.

## Automatic investigation conditions

| Condition | Example question |
| --- | --- |
| Configuration check | Does the active `web_analytics_user_column` value match the required column? |
| Schema check | Does the referenced column exist, and is its type compatible with the query? |

An unknown cause alone does not establish either condition.
The request identifies the question that resolution must answer.
Unavailable evidence must remain an explicit unknown result.

These conditions limit automatic investigation delegation.
They do not limit the direct endpoint's supported failure types.
The assignment also requires resolution of transient failures.
The dashboard provides a human request to prepare a retry-only recovery plan through `POST /resolve`.
That request does not authorize execution.

## Native retries and attempt history

Every captured failed task attempt has a PostgreSQL record.
Code handles routine failures while native retries remain.
The automatic flow calls `POST /triage` after native retries are exhausted.
Known urgent policies still require deterministic escalation before exhaustion when applicable.

Triage must receive the prior attempt history when it assesses an exhausted failure.
The final error alone is insufficient context.
Resolution must retain that history when it receives a delegated incident.
A direct resolution request must obtain the available history from incident records and Airflow.

History from the affected run is distinct from earlier successful or failed pipeline runs.
Queue delivery attempts are also distinct from native task attempts.
The exact history contract remains open in [Define endpoint contracts and incident identity](docs/wayfinder/issues/endpoint-contracts.md).

Native retry exhaustion does not authorize another retry.
A further retry still needs a policy basis and human approval.
The selected recovery plan can permit one rerun after a verified repair or confirmed upstream recovery.
Its native retry settings remain intact.
If that recovery also exhausts its retries, the system escalates without another automatic reset.

## Input and output boundaries

Resolution needs an identified live task and the evidence relevant to its failure.
Its context includes the triage result when one exists, prior attempts, pipeline policy, and current observations.
Each action identifies the Airflow instance, run, task, mapped-task index, and observed attempt.
An ambiguous target cannot authorize a write.
The exact request and response field names remain open.

The terminal action remains `retry`, `skip`, or `escalate`.
Execution status and recovery status are separate from that action.
For a retry plan awaiting approval, the agreed response includes these values:

- `action=escalate`
- `status=pending_approval`
- `proposed_action=retry`

An accepted retry request does not prove recovery.
An escalation decision does not prove notification delivery.
Approval and execution must refer to the stored plan.
The approval route records the approver and plan version, then queues execution of that stored plan.
One approval covers its displayed operations and task set.
Unused approval expires after 30 minutes.
Invalidating state or configuration changes require fresh approval.
Repeated approval requests return the recorded execution state.
Lost responses require an Airflow state check before another write.
An unresolved result stops execution and shows `Needs review`.
PostgreSQL request records preserve this behavior across worker restarts.
The reviewer can also save the current triage result and plan without approving execution.
Saving does not regenerate the plan or change Airflow.
The dashboard remembers **Reviewer name** in the browser.
Each approval records the name used at that time.
Changing the setting does not change earlier approvals.
This local MVP has no login system.

## Proposed tools

These names describe proposed tool contracts.
The complete tool set and signatures have not been selected.
The proposed LlamaIndex implementation uses `FunctionAgent`.

| Tool | Evidence or operation |
| --- | --- |
| `get_pipeline_context` | Catalog mapping, policy, owner, deadline, and dependencies |
| `get_task_context` | Current task state, native retry state, and affected dependencies |
| `get_attempt_history` | Earlier attempts and their outcomes for the affected task and run |
| `get_run_history` | Relevant earlier pipeline runs |
| `read_logs` | Bounded sections from one or several task-attempt logs |
| `read_dag_source` | Source relevant to the failed operation |
| `read_runtime_config` | Permitted active configuration values |
| `get_table_schema` | Columns and types required by the failing query |
| `check_output_quality` | Available counts, freshness, reporting-window, and source-completeness evidence |
| `get_code_changes` | Optional GitHub history associated with identified deployed versions |

Controlled executor functions can change permitted live Airflow settings and request task reruns.
These functions require approval before each remedial write.
Python code enforces policy and approval checks.
The model cannot grant its own execution permission.
The agent can describe a code change in the saved plan for human review.
It does not edit DAG files, change database schemas, or open pull requests.
Repair validation and reversal rules still need implementation details.

## Records and observation

PostgreSQL retains incident records across the service boundary.
The records include captured failures, decisions, evidence references, plans, approvals, action results, and verification outcomes.
Phoenix traces link model calls, tool calls, and outputs to the incident.
The dashboard shows the proposed action and the current approval and execution state.
Exact tables, event schemas, and retention rules remain open.

Both agents share the assignment's $3 daily LLM limit.
The shared PostgreSQL budget reserves maximum call cost before each request.
The budget resets at midnight UTC.
Missing pricing or insufficient known budget blocks model calls.
Exact prices, call limits, and token limits remain open in [Define cost limits and incident state storage](docs/wayfinder/issues/cost-state-observation.md).

## Assignment limits and open decisions

Human approval for every remedial write limits autonomous recovery.
The submission must explain that selected trade-off.

Automatic detection currently covers failed task attempts.
Successful runs with degraded output need another detection mechanism.
The direct endpoints must still support the assignment's supplied degraded-output cases.
If a live check cannot establish why reports are empty, the agent escalates unless a deadline policy already determines the result.
Tests can supply sample evidence for other outcomes.
Those tests do not establish that the live source check exists.

The following decisions remain open:

- Exact approval-response fields.
- Exact request fields, response fields, and attempt-history fields.
- Behavior when the live target or essential history cannot be established.
- Repair validation, reversal, and recovery-verification criteria.
- Investigation limits, model prices, and exact budget-ledger fields.
- Exact request-record fields and bounded state checks for uncertain write outcomes.

See [the assignment](README.md), [the triage record](TRIAGE_AGENT.md), and [the design map](docs/wayfinder/issues/agent-design-map.md).

The [implementation brief](docs/wayfinder/implementation-brief.md) contains the current flow, proposed engineering defaults, and completion checks.
