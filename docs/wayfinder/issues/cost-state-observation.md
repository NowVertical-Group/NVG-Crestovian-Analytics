---
id: cost-state-observation
title: Define cost limits and incident state storage
status: open
labels: ["wayfinder:grilling"]
parent: agent-design-map
assignee: ratniel
blocked_by: [agent-boundaries]
---

## Question

How will the system enforce the $3 daily LLM limit across concurrent incidents?
Define call limits, token limits, cost reservation, unknown usage, and the budget period.
Define incident, action, approval, and usage records that must survive a restart.
Given the selected PostgreSQL event queue, define storage for the other operational records and usage exports.
Define trace events and the dashboard view if these capabilities are in scope.
Define how structured output generation contributes to model-call cost.

## Final question round

The proposed budget period is a UTC day.
An IST day is an alternative for the user to select.
The proposed ledger is shared by both agents in PostgreSQL.
Each model request reserves its maximum permitted cost in an atomic transaction.
Unknown usage retains its reservation until reconciliation.
Missing pricing or insufficient remaining budget blocks the model request.
Known policy results can still run in code.
Unresolved incidents escalate when model investigation cannot proceed.
Formatting calls and provider retries count against the same budget.
These safeguards and the budget period await user confirmation.

## Shared daily budget decision

User answer on 30 November 2026:

Use a UTC day for the shared $3 LLM budget.
Both agents use one PostgreSQL budget ledger.
Reserve each request's maximum permitted cost in an atomic transaction before the call.
Keep the reservation when usage is unknown until reconciliation establishes the charge.
Include formatting calls and provider retries in the same limit.
Missing pricing or insufficient known budget blocks further model calls.
Known policy results can still run in code.
Unresolved incidents escalate when model investigation cannot proceed.

Exact model prices, call limits, token limits, and ledger fields remain to be specified.
This decision supersedes the earlier pending budget-period and safeguard proposals.
