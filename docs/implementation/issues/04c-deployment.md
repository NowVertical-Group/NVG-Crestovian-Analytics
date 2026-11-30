---
id: 04c
status: implemented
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

## Implementation state

The deployment files are implemented on `codex/mvp-deployment`.
Integration and live startup checks remain open.
Use [the local test guide](../../local-testing.md) for commands.

The canonical configuration is `airflow/docker-compose.yml`.
The Compose project name remains `airflow`.
The existing PostgreSQL and Airflow log volume names remain unchanged.
The public service, private resolution service, and worker use the agreed modules.
The images install the frozen dependency lockfile without development dependencies.
All base images use verified image digests.
The pinned Phoenix image reports version `22.1.0`.

The setup helper preserves existing nonempty settings.
The setup helper generates missing local secrets and encoded database addresses.
The setup helper sets `.env` permissions to `0600`.
Compose reads credentials from server environment variables.
Docker builds use an allowlist of runtime files.

`make run` stops an existing scheduler before the log ownership repair.
The root permission service changes only the Airflow log volume ownership.
Airflow initialization then runs as the configured Airflow user.
The scheduler waits for the public service's database readiness check.
Initialization no longer parses DAGs as root.

## Completed checks

These checks passed before integration.

- `make compose-check` checked the configuration without printing credentials.
- Both service images built with `uv sync --frozen --no-dev --no-cache`.
- A temporary fixture checked fresh secrets, Fernet key length, private file permissions, repeated setup, preserved values, and encoded database addresses.
- A container with networking disabled imported both agents and the shared runtime.
- That container had no `.env`, Git files, audit files, chat records, or `pytest` installation.
- A temporary Phoenix container started and passed its HTTP `/healthz` check with networking disabled.
- `bash -n airflow/bootstrap.sh` checked the retained manual initialization command.
- `git diff --check` found no whitespace errors.

## Remaining checks

Start the merged services before you close this ticket.
Check existing-volume log ownership, DAG parsing, and deployed task definitions.
Check callback delivery to the public service.
Check both agent services, worker processing, and incident-linked local traces.
Keep provider checks separate from sample-data checks.
Keep approved recovery checks separate from deployment checks.

No full stack start, provider request, Variable change, task clear, or pipeline trigger occurred for this ticket.
The log ownership repair has not run against the existing volume.
The official ASD-STE100 reference and FAQ returned HTTP 403 during this work.
A complete vocabulary and rule review remains unavailable.
The documentation does not claim full ASD-STE100 conformity.
