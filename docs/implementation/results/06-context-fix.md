# Context redaction check

Date: 30 November 2026.

The test uses the public agent runner with the native `FunctionAgent`.
An HTTP transport substitute reads the actual request stream bytes.
The test sets the sample credential value to `airflow`.
The test first failed because the JSON target lost its `airflow_instance` field.

The request hook now decodes JSON message content before redaction.
It removes credential values and private provider fields from the decoded content.
It then encodes the content for the provider request.
The test checks the target field in both requests.
It also checks credential removal from plain-text assistant content.
The existing signature continuation and request limit tests pass.

All 22 agent tests passed with local PostgreSQL.
All 89 offline tests passed with local PostgreSQL.
Each test used its own schema.
The full test run reported 1,632 dependency warnings.

```sh
UV_CACHE_DIR=/private/tmp/nvg-uv-cache /Users/ratniel/NVG-Crestovian-Analytics/.venv/bin/python -m pytest -q --disable-warnings
```

No check sent a live provider request or changed the local stack.
No check executed an Airflow write.
The official ASD-STE100 reference and FAQ returned HTTP 403.
This document does not claim full ASD-STE100 conformity.
