---
id: agent-design-map
title: Agent design for triage and resolution
status: open
labels: ["wayfinder:map"]
assignee: null
---

## Destination

Agree on an agent architecture for `POST /triage` and `POST /resolve` that covers the assignment.
Define the contracts, tools, action controls, and evaluation criteria before implementation starts.

## Notes

- Use LlamaIndex as requested by the user. Evaluate `FunctionAgent` and Workflows within that choice.
- Read [the assignment](../../../README.md), [requested capabilities](../../../REQUIREMENTS.md), and [evaluation specifications](../../../evals/README.md).
- Use the terms in [the glossary](../../../GLOSSARY.md).
- Read the existing research in [research/](../../../research/).
- Use the local `grilling` and `domain-modeling` skills for design discussions.
- Use ASD-STE100 writing rules and consistent technical names. Preserve code identifiers and UI labels.
- Use the local `unslop` skill for every question and every document that is written or changed. Use plain words and explain technical terms.
- Keep implementation outside this map. Do not change runtime code while charting decisions.
- The user must answer design questions. Recommendations do not close tickets.
- The evaluation dataset contains proposed conventions. Review them before acceptance.
- Read [the triage discussion log](../../../TRIAGE_AGENT.md) for decisions from earlier chats.
- Read [the resolution agent record](../../../RESOLVE_AGENT.md) for its decision index and open questions.
- Use the [local tracker operations](../README.md).
- Review [the implementation brief](../implementation-brief.md) before code changes. It separates selected behavior from proposed engineering defaults.

## Decisions so far

- [Define the assignment scope and additional capabilities](design-scope.md): Design both scopes with clear boundaries. Preserve the earlier event-delivery decisions.
- [Select agent boundaries and workflow ownership](agent-boundaries.md): Use separate triage and resolution services. Share supporting code and enforce approval before remedial writes.
- [Define action policy and recovery verification](action-controls.md): Execute approved settings and reruns only. Save code changes for manual handling and stop on unknown write outcomes.

## Not yet specified

Further evidence sources can become necessary after the limits of local evidence are agreed.

## Out of scope

Runtime implementation, deployment, and external incident notifications are outside this planning effort.
Changes to pipeline business logic require a later implementation task.
The future `stream_consumer` implementation and its workload-specific checkpoint settings are outside this effort.
Automatic code editing, pull-request creation, and database schema changes are outside the MVP.
