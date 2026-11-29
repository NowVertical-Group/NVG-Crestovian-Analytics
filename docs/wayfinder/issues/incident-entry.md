---
id: incident-entry
title: Define incident entry and degraded-output coverage
status: open
labels: ["wayfinder:grilling"]
parent: agent-design-map
assignee: null
blocked_by: [design-scope, endpoint-contracts]
---

## Question

Given the selected task callbacks and PostgreSQL queue, what event contract and worker handoff are required?
Define delivery, duplicate handling, and recovery after a worker failure within the callbacks-only scope.
Define how callers can supply degraded-output events when all Airflow tasks succeed.
Define incident deduplication and handling of native retry notifications.
Use the existing Airflow trigger research before selecting a policy.

## Prior context

[The triage discussion log](../../../TRIAGE_AGENT.md) records the earlier decisions.
The first automatic flow covers failed task attempts, including retry events.
It uses callbacks and one worker with a PostgreSQL application queue.
Automatic detection of degraded output is optional.
Do not reopen the callback or queue selection without new evidence or a user request.

## New event-delivery requirement

User request on 30 November 2026:

Record every error event and trigger `POST /triage` for every distinct in-scope error.
The worker must not remove events because a policy appears to give a known answer.
Put policy and current-state checks inside the triage path before an LLM call.
A triage request does not require an LLM call for a known policy result.
Store the decision even when it requires no remedial action.

The error-source scope remains open.
The user was asked whether it includes every failed task attempt or every error log record and Airflow service error.
Callbacks alone do not establish capture of every Airflow error.
If broader error sources are required, the callbacks-only capture decision needs revision.

Repeated delivery of the same source event must not create another incident action.
Keep processing retry counts separate from native task attempt counts.
Exact source-event identity remains part of this ticket.

## Proposed storage distinction

Keep the source error payload separate from later processing errors.
Keep a durable queue record for each captured source error.
Keep an append-only incident history for evidence reads, decisions, delegation, approvals, actions, and verification.
The final table names and schema are not selected.

## Failed-attempt scope and native retry decision

User clarification on 30 November 2026:

Every error means every failed task attempt, including attempts that Airflow can retry.
It does not mean every error log line or every scheduler error.
Record each captured failed attempt in PostgreSQL.

When native retries remain, deterministic code handles the event.
Do not call `POST /triage` merely because that attempt failed.
When native retries are exhausted, call `POST /triage` for the current failed task.
Recheck current state before dispatch so a stale event does not start another investigation after recovery.

This decision supersedes the earlier requirement to send every captured error to the endpoint.
It restores worker-side eligibility checks before the triage request.
The recording requirement still includes attempts that do not reach triage.
Store the rule outcome and the reason for that routing choice.

Apply known urgent policies through code without waiting for an LLM.
The catalog requires immediate escalation for corruption and certain deadline risks.
The earlier task-level corruption safeguard remains necessary.
An escalation record does not cancel a native Airflow retry.

Determine retry eligibility from authoritative Airflow state and task policy.
Do not infer it from an unverified comparison of attempt counters.
Duplicate delivery must not create duplicate triage work or remedial actions.
Callbacks-only delivery limits still apply.
Queue recovery, exact event identity, and the final storage schema remain open.

The triage dispatch must include the prior attempt history after native retry exhaustion.
See [Define endpoint contracts and incident identity](endpoint-contracts.md) for the context requirement.
