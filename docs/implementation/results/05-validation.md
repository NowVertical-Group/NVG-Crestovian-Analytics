# Evaluation preparation result

Date: 30 November 2026.

The evaluation command first failed because `scripts.evaluate` did not exist.
The implemented offline command then passed against PostgreSQL.
It passed nine selected policy cases and eight operational stage tests.
All policy cases had zero provider requests and zero operation records.
The report listed 32 unsupported dataset cases.
The three focused public HTTP tests also passed.

```sh
python -m scripts.evaluate --offline --output /private/tmp/pipeline-evaluation-ticket05.json
python -m pytest -q tests/test_evaluation.py --disable-warnings
```

The commands used the existing Python environment in the original checkout.
The commands used isolated test schemas in the local PostgreSQL database.
Provider and Airflow substitutes supplied all external responses.
These results do not establish model accuracy or live recovery.

The optional `--model` command is available for later use.
No model evaluation ran for this task.
The recorded production Google check returned HTTP 503.
The live model tool cycle remains unverified.

The user will start the full stack and perform the manual checks.
Live callback delivery, dashboard behavior, Phoenix links, and approved recovery remain pending.
No check started the full stack, seeded sample state, approved a live plan, or wrote to live Airflow.
`SUBMISSION.md` remains deferred.

The official ASD-STE100 reference and FAQ returned HTTP 403.
These documents use short sentences and consistent technical names.
No full vocabulary and rule review ran.
These documents do not claim full ASD-STE100 conformity.

## Final integration check

All 92 offline tests passed with local PostgreSQL.
The run reported 1,632 dependency warnings.
The final offline evaluation passed nine policy cases and eight operational stage tests.
The report lists 32 unsupported cases.
The commands used `uv run --frozen --env-file .env`.
The ignored `.audit/final-tests.txt` file records the test completion output.
The ignored `.audit/final-evaluation.json` file contains the evaluation report.
No check sent a live provider request or changed live Airflow state.
