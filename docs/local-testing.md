# Start and check the local stack

Use Docker with Compose v2 and Python 3.11 or later.
Install `uv` for Python checks.
Run all commands from the repository root.
Use [the manual checklist](manual-testing.md) for Swagger, callback, plan, and recovery checks.
Use [the code map](code-map.md) for implementation files and PostgreSQL tables.

## First step

Run `make run` from the repository root to build and start all services.
For an existing stack, complete [Preserve an existing stack](#preserve-an-existing-stack) first.
Then follow [Check startup](#check-startup) and [the manual checklist](manual-testing.md).

## Preserve an existing stack

Complete this section before the first `make run` on an existing stack.
Keep the existing `.env` file.
Keep its provider settings.

Set these `.env` values to the values from the existing deployment.

- `POSTGRES_USER`
- `POSTGRES_PASSWORD`
- `AIRFLOW_USER`
- `AIRFLOW_PASSWORD`
- `AIRFLOW_FERNET_KEY`
- `AIRFLOW_WEBSERVER_SECRET_KEY`

Do not generate a replacement Fernet key for existing encrypted Airflow records.
Do not change the PostgreSQL password without a separate database change.
The setup helper preserves each nonempty value.
The setup helper fills empty values.

Keep the Compose project name `airflow`.
Keep the `airflow_postgres-db-volume` volume.
Keep the `airflow_airflow-logs` volume.
Do not start the stack from two worktrees at the same time.

## Start the stack

For a new stack, let the setup helper create `.env`.
The setup helper generates local passwords and keys.
The setup helper sets `.env` permissions to `0600`.
The setup helper derives database addresses from the PostgreSQL credentials.

Start all services with one command.

```sh
make run
```

Wait for the command to complete.
Open the [dashboard](http://127.0.0.1:8000).
Open the [Swagger UI](http://127.0.0.1:8000/docs).
Open the [Airflow UI](http://127.0.0.1:8080).
Use `AIRFLOW_USER` and `AIRFLOW_PASSWORD` from `.env` for Airflow.
Open the [Phoenix UI](http://127.0.0.1:6006).

Compose publishes ports `5432`, `6006`, `8000`, and `8080` on `127.0.0.1`.
The resolution service uses `resolver:8001` inside the Compose network.
The resolution service has no host port.
The worker calls the triage service through `triage:8000`.

`make run` first stops an existing scheduler.
The permission service then corrects ownership of the existing Airflow log volume.
Airflow initialization then runs as the configured Airflow user.
The scheduler waits for the public service's `/ready` check.
That check requires PostgreSQL.
That check does not require parsed DAG definitions.

The application uses the PostgreSQL schema `pipeline_app`.
Airflow keeps its existing metadata tables.
`SCHEMA_DATABASE_URL` is a separate trusted setting for table evidence.
The local configuration uses the same PostgreSQL account for both settings.
The schema reader uses read-only transactions.

## Configure the dashboard

Set `DASHBOARD_POLL_INTERVAL_MS` to change the default refresh interval.
The value is in milliseconds.
The allowed range is 2000 to 3600000.
Each browser can set its own interval in dashboard **Settings**.

Set `DAILY_MODEL_BUDGET_USD` to change the shared daily model budget.
The dashboard shows this server limit.
The browser cannot change the shared budget.

## Check startup

Check the Compose configuration without printing credentials.

```sh
make compose-check
```

Check the public service.

```sh
curl --fail http://127.0.0.1:8000/ready
```

Check the container states.

```sh
docker compose --env-file .env -f airflow/docker-compose.yml ps
```

Check the number of parsed DAGs.

```sh
docker compose --env-file .env -f airflow/docker-compose.yml exec -T postgres \
	sh -c 'psql -U "$POSTGRES_USER" -d airflow -c "SELECT count(*) FROM serialized_dag;"'
```

The supplied fleet has six DAGs.
If the count remains zero, inspect the scheduler logs.

```sh
make logs
```

Check the latest callback target in the dashboard after an authorized test failure.
Compare its DAG, run, task, mapped index, and attempt with Airflow.
Do not trigger a test failure without separate permission.

## Watch callback delivery

Use these commands while you run an authorized callback check from [the manual checklist](manual-testing.md).

Follow the Airflow scheduler and application logs.

```sh
docker compose --env-file .env -f airflow/docker-compose.yml logs --follow airflow-scheduler triage worker
```

Check the public event receiver.

```sh
curl --fail http://127.0.0.1:8000/health
```

The callback code is in `airflow/dags/pipeline_callbacks.py`.
The DAGs attach `capture_failure` to task retry and final-failure callbacks.
The callback posts an event to `http://triage:8000/events` inside Compose.
The worker checks the event and starts investigation after retry exhaustion.
Routine native retry events stay under Airflow control.

## Run Python checks

Install the locked dependencies.

```sh
make setup
```

Run the sample-data tests against the local PostgreSQL service.

```sh
make test
```

Run the selected offline evaluation.

```sh
make eval
```

Read [the evaluation guide](../evals/README.md) for result limits and optional model checks.

Run the offline provider check.

```sh
make provider-smoke
```

This command uses an HTTP substitute.
This command records synthetic activity in the `provider_smoke` schema.
This command does not establish live provider compatibility.
Use [ticket 02b](implementation/issues/02b-runtime-permission.md) for the production provider check.
Keep the configured model and its reviewed data limits.

## Check a recovery plan

Use **Prepare recovery plan** for an exact failed target in the dashboard.
Inspect the stored plan version and all proposed operations.
Use **Save for manual review** to keep the plan without execution.
Only the human reviewer can select **Approve and execute**.

Do not approve a plan on the reviewer's behalf.
Do not create a Variable, clear a task, or start a recovery without the stored approval.
An accepted Airflow request does not prove recovery.
Check the recorded task states and run state after execution.

Open the local Phoenix UI after an authorized investigation.
Select the `pipeline-triage` project.
Find the incident ID in the trace session.
Compare both agents' calls and tools with the incident activity.
The application exports traces only to `http://phoenix:6006/v1/traces`.
Phoenix external resources, its agent assistant, and its MCP server are disabled.
The pinned Phoenix image supplies the collector and its UI.
See the [official Docker guide](https://arize.com/docs/phoenix/self-hosting/deployment-options/docker).
See the [configuration for the pinned source revision](https://github.com/Arize-ai/phoenix/blob/686ac9f8b9e2a67acb54d1ff87cef7b669f10bd2/src/phoenix/config.py).

## Stop the stack

Stop the services and keep their data.

```sh
make stop
```

Do not add `--volumes` to the stop command.
`make airflow-up` and `make airflow-down` use the same stack.

Do not run `make airflow-bootstrap` on the existing incident fleet.
That command seeds sample state, creates a Variable, and starts new runs.
Use that command only after separate approval for sample initialization.
