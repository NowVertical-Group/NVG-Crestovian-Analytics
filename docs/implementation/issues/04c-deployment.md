---
id: 04c
status: open
blocked_by: [02, 03]
---
# Local deployment

Add a Dockerfile for each agent service.
Use the public module app.main:app and the private module app.resolve_service:app.
Use python -m app.worker_main for the worker.
Coordinate these names with ticket04 before final checks.
Use one canonical Compose configuration and the existing PostgreSQL data volume.
Keep the application schema separate from Airflow metadata.
Add the local Phoenix service.
Bind published ports to loopback.
Keep credentials in server environment variables.
Exclude credentials, audit files, chat records, Git files, and virtual environments from Docker builds.

Fix the Airflow scheduler log ownership fault in initialization.
Run the callback receiver before the scheduler resumes DAG parsing.
Avoid service dependency cycles.
Use health checks for startup ordering.
Do not change live Variables or rerun failed task instances.
Do not enable Google production requests while ticket02b is pending.

Update .env.example, Makefile, and local run instructions.
Keep existing commands compatible when practical.
Provide one clear startup path for local testing.
Check Compose syntax and build the images.
Start the services after ticket04 code merges.
Check DAG parsing, callback delivery, and local traces after startup.
Record unavailable external checks.
Do not claim full ASD-STE100 conformity without a complete review.
