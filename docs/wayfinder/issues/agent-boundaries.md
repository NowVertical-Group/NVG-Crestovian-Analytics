---
id: agent-boundaries
title: Select agent boundaries and workflow ownership
status: closed
labels: ["wayfinder:grilling"]
parent: agent-design-map
assignee: ratniel
blocked_by: [design-scope]
---

## Question

Should both endpoints use one investigation agent or separate triage and resolution agents?
Define which steps need model decisions and which steps Python code must control.
Decide whether classification and GitHub access need agents, tools, or workflow steps.
Select the process and service boundaries.

## Discussion comment

User response on 29 November 2026:

The user prefers separate agents for triage and resolution because their tasks differ.
Use two agents as the design direction.
Explain the benefits of the original shared-agent proposal before further decisions.
Sharing tool implementations, evidence records, and policy checks does not require one agent.

Process boundaries, service boundaries, and the precise handoff remain open.
Classification and GitHub access remain proposed functions and tools.

## Resolution comment

Resolved with the user on 29 November 2026.
This resolution replaces the earlier proposal for one shared investigation agent.

Use two agents in two separate services.
Give each service its own agent configuration, working state, and Dockerfile.
Use LlamaIndex for both agents.
Shared Python modules can provide tool implementations, evidence formats, and policy checks.

The triage agent returns the initial action recommendation and supporting evidence.
The resolution agent owns live checks, repair planning, approved execution, and recovery verification.
The resolution agent can revise the recommendation when new evidence changes the diagnosis.
It must support a direct resolution request without a prior triage request.

Classification belongs in the triage result.
GitHub history is an optional evidence tool.
Neither capability requires another agent in the selected design.
Python code controls mandatory policy checks, approval checks, and action execution.
Every remedial write made by this system requires human approval.

Exact endpoint routing, service communication, and incident record contracts remain in
[Define endpoint contracts and incident identity](endpoint-contracts.md).
Approval scope and changed-state behavior remain in
[Define action policy and recovery verification](action-controls.md).

## Source clarification

The user selected separate agents, separate services, and the responsibility split.
Shared Python modules are an assistant implementation recommendation.
Direct resolution support follows the assignment's standalone `/resolve` example.
These supporting details did not receive separate user answers.
This clarification does not record new user approval.
