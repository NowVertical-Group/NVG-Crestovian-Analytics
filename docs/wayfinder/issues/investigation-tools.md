---
id: investigation-tools
title: Define tool selection and stopping rules
status: open
labels: ["wayfinder:grilling"]
parent: agent-investigation-map
assignee: null
blocked_by: [investigation-context]
---

## Question

How should each agent select the next tool from its current evidence and purpose?
Define when to read logs, history, live state, source, configuration, or schema.
Define when supplied context makes another read unnecessary.
Define unavailable, truncated, repeated, and conflicting evidence behavior.
Define how to reserve the final model request and expose the remaining limits.
Distinguish prompt instructions from constraints that Python must enforce.

## Related decisions

- [Define the initial agent context](investigation-context.md)
