---
id: investigation-context
title: Define the initial agent context
status: open
labels: ["wayfinder:grilling"]
parent: agent-investigation-map
assignee: ratniel
blocked_by: []
---

## Question

Which facts must Python supply before each agent's first model request?
Cover public triage, background triage, direct resolution, and delegated resolution.
Define catalog details, failure observations, exact target, attempt history, prior assessment, and remaining limits.
Define source references, observation times, availability, size limits, and credential removal.
Decide how supplied evidence can support a final assessment without another tool read.
Keep caller claims separate from trusted catalog policy and live observations.

## Discussion comment

User decision on 30 November 2026:

Python must supply the full catalog entry for the affected pipeline before either agent's first model request.
Include pipeline notes, owner, criticality, deadlines, retry policy, expected output, and downstream dependencies.
Supply only the affected pipeline's entry.
Include its source reference.
The agent does not need a tool call to obtain this catalog context.

Python must also supply the original failure observation to both agents.
Remove credentials before the model receives the observation.
Include the error code, error message, observation time, and exact DAG, run, task, and attempt when known.
Preserve these details when triage requests help from resolution.
Represent missing values as unknown.
Do not require a log read to obtain an error that the system already captured.

Python must preload attempt history and recent run history as separate sections.
For the affected task in the current run, include captured attempts, outcomes, and available errors.
For previous runs, include up to seven completed runs before the failure observation.
Include outcomes, completion times, and available retry or output information for those runs.
Represent missing history as unknown.
Keep current-run attempts separate from previous pipeline runs.

The other context decisions remain open.
