# Agent investigation case studies

Reviewed on 30 November 2026.
All three linked articles were accessible.
The findings below distinguish source claims from proposed repository behavior.

## Requirements

The [assignment](../README.md) requires structured triage and live Airflow resolution.
It requires explicit uncertainty and a daily model budget of $3.
The [implementation brief](../docs/wayfinder/implementation-brief.md) adds stored plans and human approval before remedial writes.
Use the brief for the agreed implementation behavior.

## SYNQ

Source: [Building AI Agents for Data Engineering](https://synq.io/blog/ai-agents-in-data-engineering), 24 June 2025.

SYNQ describes its product architecture and design choices.
The article does not provide an independent performance evaluation.
Its tools normalize and combine API results before the model reads them.
A fixed workflow collects routine context.
The model then selects evidence to test a suspected cause.
The investigation can follow upstream dependencies, code changes, and incident history.

Repository application: give each read a question that its result can answer.
Choose the next read after the previous result.
Do not collect all evidence kinds by default.

## AirGuard

Source: [Beyond the DAG Failure](https://builder.aws.com/content/3Gr2FEDC9RXUimoLolItv9J6NsE), 22 July 2026.

The author presents a reference architecture on AWS Builder Center.
Publication there does not establish an AWS product guarantee.
The model selects evidence iteratively.
A rule engine evaluates known failure signatures.
The loop stops when evidence is sufficient or the iteration limit is reached.
The article describes a maximum of five iterations.
Its sample loop permits multiple tool calls in one iteration.
Thus, one call per response is our design choice, not a requirement from this source.

Repository application: retain policy checks in Python.
Stop with an explicit evidence gap when the tools cannot establish a cause.
Do not equate model confidence with operational proof.

## Google Cloud

Source: [Scaling Airflow pipelines with AI agents on Managed Airflow](https://cloud.google.com/blog/products/data-analytics/scaling-airflow-pipelines-with-ai-agents-on-managed-airflow), 20 November 2026.

Google explicitly uses a fictional company.
The scenario and its performance figures are illustrative.
Repeated task failures have no traceback in task logs.
Worker memory metrics identify a memory limit problem.
Larger input events and increased traffic explain the new memory demand.
The investigation connects task attempts, metrics, data changes, and DAG logic.
A human selects the change.

Repository application: an error message can describe a symptom without establishing its cause.
Request another evidence source only when it can distinguish competing causes.
If the tools lack worker metrics, state that gap.
Do not invent an infrastructure diagnosis.

## Local constraints

The current limit is four model requests per agent investigation.
With one tool call per response, reserve the final request for `record_assessment`.
This leaves at most three investigation rounds in a fresh investigation.
A tool call to the resolution service also uses an investigation round.
The separate evidence limit of eight does not increase the model request limit.

`report_export` can succeed with zero output.
Task success alone does not establish complete source data.
`web_analytics` can expose a persistent configuration and schema mismatch.
A freshness policy can still require `skip` for a late run.
These conditions require different evidence and different decisions.

## Review limits

The official [ASD-STE100 Issue 9 reference](https://www.asd-ste100.org/assets/files/ASD-STE100_ISSUE9.pdf) returned HTTP 403.
The official [FAQ](https://asd-ste100.org/STE_faq.html) also returned HTTP 403.
No complete vocabulary or rule review was possible.
This note does not claim full ASD-STE100 conformity.
