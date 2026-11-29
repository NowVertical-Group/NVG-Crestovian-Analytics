# AirGuard: bounded investigation and explicit rules

Source: [Beyond the DAG Failure: How We Built AirGuard to Investigate Workflow Incidents](https://builder.aws.com/content/3Gr2FEDC9RXUimoLolItv9J6NsE), 22 July 2026.

## Features described in the article

| Feature | Why AirGuard uses it |
| --- | --- |
| The model selects evidence. A rule engine determines the cause. | Explicit failure signatures make conclusions reproducible and permit review. |
| Tools return structured signals from logs and metrics. | Small, consistent results reduce token use and support rule evaluation. |
| Investigation stops when evidence is sufficient or after five iterations. | A bounded loop prevents continued investigation without a limit. |
| Confidence depends on agreement between independent evidence sources. | Model certainty alone does not establish an operational cause. |
| Slack approval controls and a live dashboard expose the investigation. | Engineers can review findings and approve a proposed action. |

## Proposed use in this repository

- Enforce the `revenue_daily` corruption policy in Python before any retry.
- Combine structured signals with bounded log excerpts. Keep references to the original evidence.
- Set limits on iterations, tool calls, tokens, and daily spend.
- Show evidence and approval state in the dashboard.

The article describes a reference architecture. Rules need an explicit fallback for unknown failures.
