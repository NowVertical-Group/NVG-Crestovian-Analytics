---
id: endpoint-contracts
title: Define endpoint contracts and incident identity
status: open
labels: ["wayfinder:grilling"]
parent: agent-design-map
assignee: ratniel
blocked_by: [agent-boundaries]
---

## Question

What must triage return, and what must resolution report about execution?
Preserve the three terminal actions and the existing required response fields.
Define failure cause, evidence references, missing evidence, confidence, and action status.
Decide how to identify the run, task, mapped task, and attempt.
Define behavior when the request does not identify one run.
Decide how resolution reuses a triage result and checks its current validity.
Define service communication and the public route arrangement.
Preserve the assignment's `uvicorn app.main:app` entry point.
State which supporting services must be started for live resolution.

## Discussion context

The user selected separate triage and resolution services.
Resolution owns live checks, repair planning, approved execution, and verification.
It can revise the initial recommendation when new evidence requires a change.
The service handoff must preserve evidence identity and decision history.

## Discussion comment

User response on 29 November 2026:

Keep the existing FastAPI app as the public entry point.
It hosts triage and forwards `POST /resolve` to the separate resolution service.
Preserve `uvicorn app.main:app`.
Live resolution requires the resolution service and Airflow to be running.

While a remedial action awaits approval, return `action=escalate` and `status=pending_approval`.
Record the intended terminal action in a separate `proposed_action` field.
For example, a proposed retry has `proposed_action=retry`.
After approved execution, record the action result and verification status separately.

The user supports PostgreSQL incident records.
The user prefers LlamaIndex coordination between agents over worker-selected routing between agent calls.
Verify framework support across the selected service boundary before choosing the mechanism.
Framework coordination, network transport, and durable incident records have different responsibilities.
Coordination and response schemas were open at this stage. The later delegation decision settles coordination.

## Investigation comment

The official [multi-agent patterns](https://developers.llamaindex.ai/python/framework/understanding/agent/multi_agent/) describe native handoffs and agents exposed as tools.
Native `AgentWorkflow` handoffs select registered agent objects by name.
They do not provide automatic HTTP routing to separate agent services.

A proposed cross-service design uses a LlamaIndex tool to call the resolution service over HTTP.
The agent can select the tool. The tool controls the network request and validates the result.
This is an application of the agents-as-tools pattern.
It does not require a third LLM agent.
PostgreSQL records incident context, decisions, approvals, and action results.
Framework context alone does not establish durable incident state.

Public forwarding of `POST /resolve` remains ordinary API routing.
It does not require a triage model call.
Delegation conditions were open at this stage. The later delegation decision settles where delegation is permitted.
The `/triage` assessment contract must remain clear when delegation is available.

See [LlamaIndex service handoff findings](../../../research/llamaindex-service-handoffs.md) for the verified framework behavior and design limits.

## Delegation decision comment

User response on 29 November 2026:

Permit agent-selected delegation to resolution in the full background incident workflow.
A direct `POST /triage` request returns only the triage assessment.
The background triage agent can request a resolution plan through a LlamaIndex tool.
The tool calls the separate resolution service over HTTP.
Every remedial write still requires human approval.

Triage always produces an initial action recommendation based on its evidence.
The recommendation is `retry`, `skip`, or `escalate`.
Triage explains the recommendation and records uncertainty.
Delegation passes this recommendation and its supporting evidence to resolution.
It does not replace the triage recommendation.

The `action` field in a triage result is a recommendation.
A triage recommendation of `retry` does not imply approval or execution.
The agreed `action=escalate` and `status=pending_approval` convention applies to a resolution result that awaits approval.
Resolution checks live conditions and can revise the recommendation before it proposes an action plan.

Exact response schemas and incident identity rules remain open.

## Investigation delegation criteria

User decision on 30 November 2026:

Use configuration checks and schema checks as the automatic investigation-delegation conditions.
The request must identify the unresolved configuration or schema question.
An unknown cause alone is not a sufficient delegation reason.
The resolution service obtains the relevant evidence and returns a supported finding or an explicit unknown result.

These conditions apply to triage's automatic investigation request.
They do not limit the direct `/resolve` endpoint to configuration or schema failures.
The assignment also requires live resolution of transient failures.
The route for retry-only recovery planning remains open.
No additional automatic trigger for retry-only planning is agreed here.

## Prior native attempts in agent context

User clarification on 30 November 2026:

When native retries are exhausted, triage must know that earlier retries already occurred.
Include the affected task's prior attempt history in the triage context.
Preserve that history in a resolution handoff.
The final exception message alone does not meet this requirement.

The context must distinguish task attempts from queue delivery attempts.
It must also distinguish attempts within the affected run from earlier pipeline runs.
The history includes the available outcomes and supporting evidence for those attempts.
Current Airflow state must establish whether native recovery is still pending.

Exact count fields, per-attempt fields, and missing-history behavior remain open.
Do not silently represent unavailable history as zero prior retries.

## Final question round

The user requested a final question round before implementation on 30 November 2026.
The supplied plan review identifies target ambiguity and incomplete action handoffs.

The first questions ask whether to bind each action to an exact target and how retry-only incidents reach resolution planning.
The proposed target includes the Airflow instance, run, task, mapped-task index, and observed attempt.
The proposed short-request behavior permits selection only when one unambiguous target exists.
Otherwise, the result escalates without a write.

The proposed retry-only route is a dashboard request to prepare a recovery plan.
This request permits investigation but does not authorize execution.
Automatic retry-plan delegation is an alternative that would extend the currently selected investigation conditions.
These proposals await the user's answers.

## Exact target and retry-plan entry decisions

User answers on 30 November 2026:

Each proposed action identifies the exact Airflow instance, DAG run, task, mapped-task index, and observed attempt.
Show this target to the human reviewer so the failure and proposed operation are clear.
Preserve the identified target in evidence, plans, approval records, and action results.

The assignment's short DAG and task request can be normalized only to one unambiguous target before a write.
An ambiguous target requires escalation without a write.
Exact request field names and the response schema remain open.

For retry-only recommendations, the dashboard provides a human request to prepare a recovery plan.
The request calls `POST /resolve`.
Plan preparation permits investigation but does not authorize a remedial write.
The human reviews the concrete plan before approving execution.
Configuration and schema checks remain the automatic investigation-delegation conditions.

These answers settle the earlier target composition and retry-plan entry questions.
Approval scope, expiry, execution resume, and recovery retry allowance remain open.

Approval scope, expiry, and the execution trigger were later selected in
[Define action policy and recovery verification](action-controls.md).
The additional recovery retry allowance remains open.

The recovery rerun allowance was later selected in the same action-policy ticket.
Its current decision preserves native retry settings for one approved recovery rerun.

## Save a plan for manual review

User request on 30 November 2026:

The reviewer can save the triage result and resolution plan as they are.
Saving preserves the plan version, target, evidence references, proposed changes, and explanation.
It does not apply a change or queue execution.
It does not regenerate the plan.

The reviewer can use the saved record to investigate or make a business-code change through their normal review process.
This option exists alongside the approved execution flow.
The proposed dashboard labels are **Save for manual review** and **Approve and execute**.
The execution option is available only for supported operations with valid approval.

The user has not selected automatic code editing or automatic pull-request creation.
The repair write scope remains in [Define action policy and recovery verification](action-controls.md).
