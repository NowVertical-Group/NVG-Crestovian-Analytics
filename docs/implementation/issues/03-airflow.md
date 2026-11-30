---
id: 03
status: closed
blocked_by: [01]
---
# Airflow events and execution

Implement the Airflow 2.9.3 adapter and worker execution.
Use the core contracts, store, and policy checks.
Read live task identity, logs, task states, configuration, and schema.
Reject ambiguous short targets.
Check same-run attempts and preserve missing history.

Install callbacks for failed attempts and native retry attempts in all six DAGs.
Record each captured failure in PostgreSQL through the public event route.
Do not trigger model calls while native retries remain.
Prevent native retries on the revenue corruption case at the task boundary.
Do not cancel other native retries.

Prepare bounded plans with exact task sets and current values.
Permit only the allowed Airflow Variable repair and exact task reruns.
Keep database schema reads read-only.
Keep code changes for manual handling.
Include affected upstream-failed downstream tasks and preserve successful tasks.
Use the clearTaskInstances dry run to check the displayed task set.
Validate the repair before the rerun.

Require stored approval for every remedial write.
Expire unused approval after 30 minutes.
Check state, configuration, task set, and plan version before execution.
Create an operation record before each write.
Lock stable task targets and shared settings across plan versions.
After a lost response, inspect Airflow before any further write.
Stop with Needs review if the outcome is unknown.
Allow one approved recovery rerun with native retry settings unchanged.
Escalate after that recovery fails.
Separate accepted execution from observed recovery.

Test adapter and worker behavior at the agreed interfaces.
Do not change the public FastAPI routes or dashboard in this ticket.

## Implementation result

The code from `codex/mvp-airflow` is merged into `codex/agent-mvp`.
The integration merge passed all 70 tests with PostgreSQL.
The merge passed `git diff --check`.
All seven Python files in `airflow/dags/` passed AST syntax checks.
The adapter, worker, executor, and callback interfaces are in [the Airflow reference](../airflow-interfaces.md).
Sample-data tests use a synthetic Airflow service.
Transaction and concurrency tests use separate PostgreSQL test schemas.

Read-only live checks confirmed the failed web analytics attempt and missing Variable.
The trusted schema reader confirmed `user_id` in `public.web_events`.
The deployed task-definition API remains unavailable.
The adapter blocks an executable plan when that evidence is unavailable.
No live Variable change, task clear, task trigger, or clear preview was submitted.
Live callback delivery and approved recovery checks remain for the service and validation tickets.
