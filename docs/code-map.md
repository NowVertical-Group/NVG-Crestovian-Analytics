# Runtime code map

The application has two agent services and one worker.
Python code owns approval and execution.

## Request and agent files

| File | Responsibility |
| --- | --- |
| `app/main.py` | Public routes, dashboard, incident views, and plan commands. |
| `app/resolve_service.py` | Private `/resolve` route and stored plan response. |
| `app/service.py` | Shared service setup, readiness, incident context, and private HTTP address checks. |
| `app/models.py` | Events, exact targets, decisions, plans, operations, and request validation. |
| `agents/triage_agent.py` | Triage `FunctionAgent` construction. |
| `agents/resolve_agent.py` | Resolution `FunctionAgent` construction. |
| `agents/prompts/triage.md` | Triage instructions. |
| `agents/prompts/resolve.md` | Resolution instructions. |
| `agents/tools.py` | Bounded evidence tools and the background resolution question. |
| `app/agent_runtime.py` | Model settings, guarded calls, validated assessments, and plan preparation. |

## Policy, storage, and execution files

| File | Responsibility |
| --- | --- |
| `app/policy.py` | Pipeline policies, urgent escalation, plan rules, and recovery rules. |
| `app/triage.py` | Catalog lookup, DAG mapping, and sample run history. |
| `app/history.py` | Run history at the event time. |
| `app/airflow.py` | Trusted Airflow client, exact target lookup, evidence, plan preparation, and permitted writes. |
| `app/airflow_worker.py` | Callback capture, native retry routing, job processing, and recovery checks. |
| `app/worker_main.py` | Worker process and HTTP investigation client. |
| `app/worker.py` | Durable incidents, plans, approvals, jobs, operations, and budget reservations. |
| `app/store.py` | PostgreSQL schema and transactions. |
| `app/recovery.py` | Approval checks, precondition checks, ordered operations, and recovery verification. |
| `app/redaction.py` | Credential removal. |
| `app/observability.py` | Incident trace links and local Phoenix export. |
| `app/static/dashboard.js` | Dashboard activity, plan actions, and reviewer name. |
| `airflow/dags/pipeline_callbacks.py` | Failed-attempt and zero-output event callbacks. |
| `airflow/docker-compose.yml` | Local service addresses, ports, volumes, and readiness order. |
| `scripts/evaluate.py` | Selected policy checks, stage checks, and optional model checks. |

## PostgreSQL tables

The runtime uses the `pipeline_app` schema by default.
`DATABASE_SCHEMA` can change this name.
Airflow metadata stays in its existing schema.
Tests create unique `test_*` schemas.
The provider smoke command uses `provider_smoke`.

| Table | Stored data |
| --- | --- |
| `incidents` | Exact target identity, current status, and incident document. |
| `events` | Captured event, source document, and incident link. |
| `activity` | Agent evidence, messages, and incident changes. |
| `jobs` | Investigation, execution, and verification jobs with worker leases. |
| `plans` | Immutable plan identity and version with current status. |
| `approvals` | Reviewer label, approved version, approval time, expiry, and use time. |
| `operations` | Exact operation target, durable intent, status, and result. |
| `resource_locks` | The operation that owns a task or setting. |
| `budget_days` | Committed model reservations for each UTC day. |
| `model_calls` | Provider request reservation, usage, cost, and response status. |
| `agent_limits` | Request count, evidence count, and investigation start time. |

Use read-only queries for manual inspection.
Use the API for plan state changes.
An approval covers one stored plan version and its displayed operations.
An unused approval expires after 30 minutes.
The reviewer name is an audit label.
The local MVP does not verify the reviewer's identity.
