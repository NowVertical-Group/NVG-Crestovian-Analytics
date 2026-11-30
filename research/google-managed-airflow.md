# Google Cloud: diagnosis across logs, metrics, and code

Source: [Scaling Airflow pipelines with AI agents on Managed Airflow](https://cloud.google.com/blog/products/data-analytics/scaling-airflow-pipelines-with-ai-agents-on-managed-airflow), 20 November 2026.

The article uses a fictional company. Its agent outputs and performance figures are illustrative.

## Features described in the article

| Feature | Why the example uses it |
| --- | --- |
| The console agent compares task attempts with worker memory metrics. | Task logs alone do not explain the memory failure. |
| Diagnosis includes DAG logic and changes to incoming data. | A mobile release increases event size without a DAG change. |
| The console agent only reads. A coding agent supports reviewed changes. | People retain control of production changes. |
| Compatibility checks precede migration and deployment checks follow it. | A proposed fix must fit the installed Airflow version. |

## Proposed use in this repository

- Identify the affected run and attempt before comparing logs and metrics.
- Compare the last successful run with the first failed run. Include changes to upstream systems.
- Show evidence and proposed actions in the dashboard before human approval.
- Check compatibility with this repository's Airflow 2.9.3 environment.

The example also replaces hourly batches with bounded file tasks. That pipeline redesign is outside our current triage scope.
