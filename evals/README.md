# Evaluate sample decisions

Run commands from the repository root.
Use the dependencies from `uv.lock`.
Use PostgreSQL for all storage checks.

## Run offline checks

```sh
make eval
```

To save the report, use this command.

```sh
uv run --env-file .env python -m scripts.evaluate --offline --output /private/tmp/pipeline-evaluation.json
```

The command returns JSON.
Exit code `0` means that all selected checks passed.
Exit code `1` means that a check failed or could not complete.
The command uses `TEST_DATABASE_URL`.
Its default is `postgresql://airflow:airflow@localhost:5432/airflow`.
Each run creates a unique `test_evaluation_*` schema.
The command removes that schema after the decision checks.
The stage tests use their own unique test schemas.
The command does not start services.
The command does not contact Google or live Airflow.

## Read the report

The `policy` results cover these sample cases.

| Case | Check |
| --- | --- |
| D06 | The deprecated market feed returns `skip`. |
| D07 | Source corruption returns `escalate`. |
| D09 | A missed revenue deadline returns `escalate`. |
| D16 | Unexplained zero output returns `escalate`. |
| D19, D20 | The export cutoff returns `skip`. |
| E01, E02 | An unknown pipeline or type returns `escalate`. |
| E05 | A negative retry count returns HTTP 422. |

Each policy check uses public `POST /triage` behavior.
Each check compares the action with the independent label in `cases.json`.
Each check also requires zero provider requests and zero operation records.
A provider transport that rejects requests protects the offline path.
These checks do not score model accuracy.
They do not check every phrase in `required_evidence`.
They do not claim all behavior in a selected dataset case.

The `stages` results contain eight existing tests.
Each result names the test and its stage.
These tests check evidence, pending approval, approved test execution, recovery, and the shared budget.
Provider and Airflow substitutes supply external responses.
A synthetic reviewer approves only test plans in isolated PostgreSQL schemas.
The execution tests do not approve a live plan or change Airflow.
The recovery test distinguishes a native retry from an exhausted recovery.
The report does not count these tests as full dataset cases.

The `unsupported_case_ids` field lists every dataset case that the selected mode does not score.
This field includes cases with partial coverage in other tests.
Use `make test` for the full sample-data suite.

## Run optional model checks

Run this command only when you intend to send sample data to the configured provider.
Set `LLM_API_KEY`, `LLM_BASE_URL`, and `LLM_MODEL` in `.env` first.

```sh
uv run --env-file .env python -m scripts.evaluate --model --output /private/tmp/pipeline-model-evaluation.json
```

This mode sends D01 and E12 through public `POST /triage` and the guarded `AgentRunner`.
D01 supplies a transient CRM timeout with safe replay evidence.
E12 supplies an uncertain report upload with no destination receipt.
The expected actions are `retry` and `escalate`.
The event metadata contains only sample input evidence.
The expected labels stay outside model input.
Sample logs and task state come from the read-only sample backend.
No sample backend method can execute an Airflow operation.
The sample backend returns no run history.
Local DAG source remains available through the normal evidence tool.
These checks do not establish live evidence access.

This mode requires `LLM_API_KEY` and `DATABASE_URL`.
It uses `DATABASE_SCHEMA`, with default `pipeline_app`.
Keep this schema equal to the runtime schema.
The model calls share the runtime daily budget ledger.
Do not select a separate schema to bypass the budget.
The mode preserves its incident and call records.
It does not remove the runtime schema.
Each agent has at most four requests, eight evidence reads, and 120 seconds per incident.
Both agents share the USD 3 limit for each UTC day.
Unknown usage keeps its reservation.
The runner does not retry provider requests automatically.

Inspect the call records before you interpret the action score.
`provider_unavailable` means that a recorded provider response has a temporary error status.
`no_valid_model_assessment` means that the request produced no validated final assessment.
Neither result counts as a correct model decision.
A `passed` result requires a model request and a validated decision with the expected action.
Review the reason, evidence references, and uncertainty separately.
The action check does not establish that every expected explanation is present.
This mode does not score the operational stages.

The recorded production Google check returned HTTP 503.
The live tool cycle and final assessment remain unverified.
See [the runtime check record](../docs/implementation/results/02b-runtime.md).
No real model evaluation ran for ticket 05.

## Dataset limits

[cases.json](cases.json) contains sample inputs and independent expected results.
The file has 41 cases.
All case times use UTC.
Cases use 22 July 2026 unless their input specifies another date.
Sample evidence is not an observation from the running stack.
The original cases combine recommendation, approval, execution, and recovery assumptions.
A recommendation of `retry` does not approve or execute a write.
The runner scores only the selected behavior described above.
Confirmed inactivity and recovered late data remain sample-only specifications.
The system has no independent live source-completeness integration.
`eval_scenario_state` is scenario control data.
Do not use that table as decision evidence.
