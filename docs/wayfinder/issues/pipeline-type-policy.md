---
id: pipeline-type-policy
title: Define the pipeline type policy interface
status: open
labels: ["wayfinder:grilling"]
parent: agent-design-map
assignee: null
blocked_by: [design-scope, agent-boundaries]
---

## Question

Which responsibilities belong to each pipeline type policy?
Define how evidence requirements, replay permission, and action planning depend on pipeline type.
Define the supported policies for the current catalog types.
Define behavior for unsupported types without applying batch retry rules to a stream consumer.
Keep the investigation workflow reusable when a new type is added.

The user-provided pre-implementation review makes this interface question specific enough to decide.
The future stream implementation and its workload details remain outside this ticket.
