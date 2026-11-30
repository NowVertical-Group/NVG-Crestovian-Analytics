---
id: investigation-communication
title: Define evidence exchange between agents
status: open
labels: ["wayfinder:grilling"]
parent: agent-investigation-map
assignee: null
blocked_by: [investigation-context]
---

## Question

What must triage send when it asks resolution a specific question?
Define the recommendation, supporting observations, original error, exact target, attempt history, and evidence references.
Define what resolution returns and how triage uses that result within its remaining requests.
Decide how to preserve an initial recommendation before the final assessment tool ends the agent run.
Keep direct resolution possible without a prior triage assessment.
Define how to handle stale, missing, or conflicting evidence across the service boundary.

## Related decisions

- [Define the initial agent context](investigation-context.md)
