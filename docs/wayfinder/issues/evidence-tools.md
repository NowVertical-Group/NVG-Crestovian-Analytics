---
id: evidence-tools
title: Select evidence tools and source requirements
status: open
labels: ["wayfinder:grilling"]
parent: agent-design-map
assignee: ratniel
blocked_by: [agent-boundaries]
---

## Question

Which tools are necessary for the six assignment scenarios?
Define bounded log reads, catalog and policy reads, run history, task state, DAG source, configuration, and schema reads.
Define independent evidence for degraded output.
Decide whether GitHub history is required for the first version.
Define how a source version maps to the code deployed for a run.
Define evidence time, source, truncation, and credential removal.
Define how unavailable evidence affects the decision.

## Discussion comment

User response on 29 November 2026:

Use local DAG source and configuration first.
GitHub history is an optional evidence tool for the first version.
The remaining tool contracts are open.

## Live source-evidence question

The local report DAG does not provide an independent source-completeness check.
The proposed live behavior is escalation when zero output remains unexplained.
An existing deadline policy can still determine a no-write result.
Confirmed inactivity and late-data recovery cases would remain explicitly simulated until a real source check exists.
The alternative is to add an independent source integration now.
This scope question awaits the user's answer.

## Zero-output evidence decision

User answer on 30 November 2026:

If the live system cannot explain zero reports with independent evidence, escalate.
An existing deadline policy can still determine the result.
Do not add a new independent source check to this MVP.

Cases for confirmed inactivity or recovered late data can use sample test inputs.
For example, a test can supply a statement that all source data has arrived and no reports are due.
That statement is supplied test data, not an observation from the running Airflow system.
Describe those results as **tests with sample data**.
Describe results obtained from the running system as **live system checks**.
A successful test with sample data does not prove that a live source check exists.

The user asked for this distinction in plain language after the earlier word **simulated** caused confusion.
