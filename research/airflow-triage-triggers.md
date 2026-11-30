# Airflow triage trigger facts

Checked on 29 November 2026. Airflow references use version 2.9.3 unless stated otherwise.
This note records facts and design limits. It does not select a trigger policy.

## Repository constraints

- The environment uses `apache/airflow:2.9.3`, `LocalExecutor`, PostgreSQL, and Basic authentication for the REST API. The DAG directory permits writes. See [Docker Compose](../airflow/docker-compose.yml).
- The six DAGs set native retry counts and delays. They do not define `on_failure_callback` or `on_retry_callback`. See [DAG files](../airflow/dags/).
- `POST /triage`, `POST /resolve`, and the $3 daily LLM limit remain requirements. `skip` means no remedial write. It does not cancel native retries. See [requirements](../REQUIREMENTS.md).

## Task callbacks and DAG callbacks

| Event | Verified behavior |
| --- | --- |
| Task attempt fails; another retry is available | Failure handling sets `up_for_retry` and selects `on_retry_callback`. |
| Task fails; no retry is available | Failure handling sets `failed` and selects `on_failure_callback`. |
| Failure forces the task to fail | Failure handling selects `on_failure_callback` without another retry. |

These branches come from [`TaskInstance.fetch_handle_failure_context`](https://airflow.apache.org/docs/apache-airflow/2.9.3/_modules/airflow/models/taskinstance.html#TaskInstance.fetch_handle_failure_context).

A DAG callback reports the DAG run outcome. It does not report each failed attempt. Airflow determines normal DAG run completion from terminal task states and leaf tasks. A successful `all_done` leaf can make the DAG run succeed after an earlier task failure. Thus, waiting for DAG failure can delay or miss a task incident. See [DAG run status](https://airflow.apache.org/docs/apache-airflow/2.9.3/core-concepts/dag-run.html#dag-run-status).

A DAG callback receives context from one task instance and a `reason`. That task instance need not be the failed task. Version 2.9.3 selects `tis[-1]`. See [`DAG.fetch_callback`](https://github.com/apache/airflow/blob/2.9.3/airflow/models/dag.py#L1353-L1400).

## Coverage limits

The callback guide describes callbacks for state changes caused by worker execution. Manual UI or CLI state changes do not invoke these callbacks. The guide directs callback error investigation to scheduler logs. A callback error does not establish delivery to another service. See [callbacks](https://airflow.apache.org/docs/apache-airflow/2.9.3/administration-and-deployment/logging-monitoring/callbacks.html).

The source has additional failure paths. The scheduler can request a task callback when executor results conflict with a queued task state. Zombie detection also requests task failure handling. These paths can supply a message string instead of a Python exception. If the scheduler cannot load the task during executor result handling, it can set the state without this callback path. See [executor result handling](https://github.com/apache/airflow/blob/2.9.3/airflow/jobs/scheduler_job_runner.py#L678-L723) and [zombie detection](https://github.com/apache/airflow/blob/2.9.3/airflow/jobs/scheduler_job_runner.py#L1537-L1586).

A DAG parse error is a separate condition. The processor records import errors. For an existing task callback request, it can still advance task failure state with a stored DAG definition. It skips DAG callbacks when no parsed DAG is available. A parse error alone does not guarantee a failed task attempt or a usable callback. See [DAG processor](https://github.com/apache/airflow/blob/2.9.3/airflow/dag_processing/processor.py#L665-L731) and [import error processing](https://github.com/apache/airflow/blob/2.9.3/airflow/dag_processing/processor.py#L773-L788).

## Context and identity

Task failure handling assigns the error to `context["exception"]`. Use `context["task_instance"]` or `context["ti"]` for task identity. Its `log_url` opens logs for the run, task, and `map_index`. The URL does not select an attempt. The Python `try_number` property changes with task state. `prev_attempted_tries` gives the stored attempt count. See [`TaskInstance` source](https://airflow.apache.org/docs/apache-airflow/2.9.3/_modules/airflow/models/taskinstance.html).

Airflow exposes no universal business `error_code` in its task instance API schema. This is a schema finding. A triage adapter must obtain such a code from application evidence or leave it unknown. The REST API returns stored `_try_number` as `try_number`, and `run_id` as `dag_run_id`. See [task instance schema](https://github.com/apache/airflow/blob/2.9.3/airflow/api_connexion/schemas/task_instance_schema.py#L34-L81).

## Scheduled API polling as a possible fallback

The stable API supports task instance reads, run reads, import error reads, and attempt log reads. Relevant paths under `/api/v1` include:

- `GET /dags/{dag_id}/dagRuns/{dag_run_id}/taskInstances`
- `POST /dags/~/dagRuns/~/taskInstances/list` for batch reads with filters.
- `GET /importErrors`
- `GET /dags/{dag_id}/dagRuns/{dag_run_id}/taskInstances/{task_id}/logs/{task_try_number}` with optional `map_index`.

See the [version 2.9.3 API specification](https://github.com/apache/airflow/blob/2.9.3/airflow/api_connexion/openapi/v1.yaml).

Design inference: scheduled reads can find persistent failed states when callbacks are absent. They do not reconstruct every intermediate state transition. An API outage also prevents those reads. A possible adapter would retain `dag_id`, `dag_run_id`, `task_id`, `map_index`, and the actual attempt number. It would remove duplicate observations and read current state before an action. The polling interval, storage, and delivery method remain undecided.

## Native retries and queues

Airflow already controls `retries`, `retry_delay`, `retry_exponential_backoff`, and `max_retry_delay`. See [`BaseOperator` parameters](https://airflow.apache.org/docs/apache-airflow/2.9.3/_api/airflow/models/baseoperator/index.html#airflow.models.baseoperator.BaseOperator). Design inference: an independent automatic retry loop can conflict with that control. A retry notification alone is insufficient reason for another remedial retry.

`LocalExecutor` uses local processes and internal task/result queues. See [LocalExecutor](https://airflow.apache.org/docs/apache-airflow/2.9.3/core-concepts/executor/local.html). `CeleryExecutor` uses a broker for execution commands and a result backend for command status. See [Celery provider 3.6.2](https://airflow.apache.org/docs/apache-airflow-providers-celery/3.6.2/celery_executor.html). This provider reference explains the architecture; it does not identify an installed provider version. Design inference: neither execution queue defines a business incident queue or the contract for `/triage`.

## Repository limits and decision record

- [`report_export`](../airflow/dags/report_export.py) returns warnings for zero rows. Its tasks can all succeed. Failure callbacks and failed-state polling miss this degraded output.
- [`revenue_daily`](../airflow/dags/revenue_daily.py) raises an ordinary `Exception` for corruption and configures three retries. Its notes prohibit automatic retries for corruption. The code and policy conflict.
- The [discussion log](../TRIAGE_AGENT.md) records the agreed scope and trigger decisions. No runtime test established end-to-end callback delivery or recovery after an outage.

## Writing reference

The official site identifies ASD-STE100 Issue 9, dated 15 January 2025, as current. It contains writing rules and a dictionary. See the [official site](https://www.asd-ste100.org/) and [current-issue information](https://www.asd-ste100.org/STE_faq.html). This note uses short sentences and consistent technical names. It has not had a complete vocabulary and rule review.
