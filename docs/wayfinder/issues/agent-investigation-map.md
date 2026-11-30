---
id: agent-investigation-map
title: Improve agent context and investigation
status: open
labels: ["wayfinder:map"]
assignee: null
---

## Destination

Agree on the context, communication, tool selection, and final assessments for both agents.
Define acceptance criteria before implementation starts.

## Notes

- The user confirmed this destination on 30 November 2026.
- Use the local tracker operations in [Local decision tracker](../README.md).
- Use the local wayfinder, grilling, domain-modeling, technical-writing, and unslop skills.
- Use the terms in [the glossary](../../../GLOSSARY.md).
- Keep four model requests per agent investigation.
- Permit one tool call per model response.
- Reserve the final model request for `record_assessment`.
- Keep the shared daily model budget of $3.
- Preserve approval before remedial writes.
- Preserve public triage assessment and background delegation boundaries.
- Use [the implementation brief](../implementation-brief.md) for existing agreed behavior.
- Link to earlier decisions in [Agent design for triage and resolution](agent-design-map.md).
- Use [the case study review](../../../research/agent-investigation-case-studies.md) as supporting research.
- Inspect runtime code before making claims about supplied context.
- Recommendations remain proposals until the user answers.
- Keep implementation outside this map.
- Use short sentences and consistent technical names.
- No complete ASD-STE100 vocabulary and rule review has been performed.

## Decisions so far

## Not yet specified

Further evidence sources can become necessary if the supplied context and existing tools cannot distinguish a failure cause.
The need for those sources depends on the agreed acceptance cases.

## Out of scope

Runtime implementation and deployment belong to the next effort.
Changes to existing approval policy, model limits, or the daily budget are outside this effort.
Automatic code changes and database schema writes remain outside the MVP.
