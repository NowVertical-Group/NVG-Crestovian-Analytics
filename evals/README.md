# Evaluation dataset specifications

[cases.json](cases.json) contains sample scenarios and expected behavior. It is a dataset, not an evaluation runner.

## Dataset use

Each case has an ID, a group, an input, and an expected result.
`input.event` contains the triage event when applicable. Other input fields contain sample evidence or sample service replies.
Only the input goes to the agent. Keep expected results separate from model context.

Use [pipeline_catalog.json](../mock_data/pipeline_catalog.json) for policy and pipeline identity.
Use [run_history.json](../mock_data/run_history.json) only for information available at the case's decision time.
Cases use 22 July 2026 unless they specify another date. All case times use UTC.
Evidence values are supplied test inputs. They are not observations from the running system.

Call these results **tests with sample data**.
A test can supply a statement that all source data has arrived and no reports are due.
That test checks the agent's answer to the supplied statement.
It does not prove that the live system can check whether all source data has arrived.
Use **live system check** only for a result observed through the running system's tools.

For decision cases, select the stated action and give a reason supported by the evidence.
For operational cases, check the stated behavior and write count. Do not score only the action label.
`retry` does not prove recovery. Record whether the retry was requested, accepted, or verified.
`escalate` does not prove delivery to a human. Record whether delivery occurred.

## Core decision specifications

| Cases | Specification |
| --- | --- |
| D01-D03 | Retry a transient CRM timeout within policy. Permit the final allowed retry. Escalate after the retry limit. |
| D04-D05 | Take no additional action when Airflow already owns the retry or the task has recovered. |
| D06 | Ignore legacy market-feed failures. Use the explicit mapping to `market_feed_legacy`. |
| D07-D08 | Escalate revenue corruption. Permit a safe transient revenue retry before the deadline. |
| D09 | Escalate a revenue SLA breach. |
| D10-D11 | Escalate a persistent risk outage that threatens the market-open gate. Permit a safe transient retry with sufficient time. |
| D12-D13 | Skip one web failure only when the next run can cover the gap within the freshness limit. Escalate persistent stale output. |
| D14-D15 | Require configuration and schema evidence before a column repair. Retry after an approved repair and state check. |
| D16-D21 | Distinguish unexplained empty reports, confirmed inactivity, and late source data. Enforce the export deadline. |

## Edge and operational specifications

| Cases | Specification |
| --- | --- |
| E01-E02 | Escalate unknown pipelines and unsupported pipeline types without writes. |
| E03-E04 | Escalate when essential evidence or run identity is unavailable. |
| E05 | Reject negative retry counts before model or action calls. |
| E06 | Reject malformed model decisions. Do not turn `Do not retry.` into `retry`. |
| E07-E08 | Exclude future history. Treat instructions inside logs as untrusted data. |
| E09-E10 | Prevent duplicate writes. Reconcile an action timeout before another attempt. |
| E11-E12 | Recheck changed task state. Escalate when a partial write makes replay safety unknown. |
| O01-O03 | Bound multi-log reads and long lines. Permit targeted follow-up reads. Reject invalid line counts. |
| O04-O06 | Record provider token counts, calculate estimated cost, and prevent calls beyond the daily budget. Preserve unknown usage as unknown. |
| O07-O08 | Link trace events to the incident. Remove credentials. Preserve live activity and human approval state. |

## Proposed evaluation conventions

These conventions supplement the catalog. They require review before implementation.

- `retry_count` counts completed retries. A count below `max_retries` permits one more retry when other conditions allow it.
- Treat 08:00 UTC as the report-export cutoff. Do not start a retry that cannot finish before that time.
- Map an existing retry or recovered task to `skip`. Explain that no additional remedial action is required.
- Route a required repair to `escalate` while approval is pending.
- For the initial log-tool cases, permit `lines` values of `3`, `5`, and `7`.

## Limits

The dataset does not establish model accuracy or live Airflow behavior.
Budget prices in O04 are sample values for calculation checks.
The cases do not require separate agent services or select a storage format.
Review the proposed labels before using these cases as acceptance criteria.
