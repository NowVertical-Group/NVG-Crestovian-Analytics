---
id: design-scope
title: Define the assignment scope and additional capabilities
status: closed
labels: ["wayfinder:grilling"]
parent: agent-design-map
assignee: ratniel
blocked_by: []
---

## Question

Which capabilities must the first implementation include?
Separate the assignment requirements from the dashboard, human approval, Phoenix traces, and additional integration requests.
Define which capabilities need a complete implementation and which need only an extension point.

## Resolution comment

Resolved with the user on 29 November 2026.

Design both the assignment endpoints and the additional capabilities in `REQUIREMENTS.md`.
Keep their scope boundaries clear.
Include the live dashboard, human approval, Phoenix traces, cost tracking, and evaluations in the design.
This decision authorizes design work. Runtime implementation remains a separate task.

The existing decisions in [the triage discussion log](../../../TRIAGE_AGENT.md) remain applicable.
Use task callbacks and a PostgreSQL application queue for automatic event delivery.
Automatic detection covers failed task attempts in the first version.
Automatic detection of degraded output from successful runs remains optional.
That detection limit does not remove the assignment's endpoint assessment scenarios.
