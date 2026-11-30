# Runtime activation check

Date: 30 November 2026.

The user approved the runtime data and Google destination.
The local approval record is `.audit/runtime-approval-source.md` in the original checkout.
The approval record stays outside Git.
The runtime uses `gemma-4-31b-it` at the approved Google endpoint.
No check changed the model or price tier.

## Offline checks

The activation test first failed at the production guard.
The test passed after the reviewed activation change.
The test uses the default HTTP client path with a substitute at the HTTP transport boundary.
It checks the endpoint, model, input limit, output limit, redaction, and stored request reservation.
Other tests reject an unapproved destination and missing model prices before transmission.

A separate regression test first failed for malformed response bodies.
The response hook now validates JSON objects, choices, messages, tool calls, and usage objects.
A malformed response cannot remove its HTTP status from the ledger.
Unknown usage keeps its reservation.
Provider usage fields cannot replace the observed HTTP status or configured model.
The signature continuation checks still pass.

The focused command passed all 33 tests with local PostgreSQL.

```sh
python -m pytest -q tests/test_runtime_activation.py tests/test_agents.py tests/test_budget.py
```

The checks used the existing agent-worktree Python environment.
The dependency checks reported 1,284 deprecation warnings.
The provider substitutes sent no external requests.
The repeatable offline smoke command also passed.
It used two substitute requests and returned a typed assessment.
Its incident ID is `bf9eabe9-935e-41c7-84fe-f389e8ab8187`.

```sh
python -m scripts.provider_smoke --offline --case-id runtime-offline-final-20261130 --max-requests 3
```

## Integration check

The runtime branch merged into `codex/agent-mvp` without conflicts.
The merge preserves the service history, assessment, and manual-plan behavior.
All 88 combined offline tests passed with PostgreSQL on 30 November 2026.
The test run reported 1,560 dependency warnings.
The command used the existing `.env` and the frozen lockfile.

```sh
UV_CACHE_DIR=/private/tmp/nvg-uv-cache uv run --frozen --env-file .env pytest -q --disable-warnings
```

The integration check used external service substitutes.
It sent no Google request.
It did not start the full stack or execute a recovery operation.

## Live provider checks

Both checks used the production runner and the `provider_smoke` PostgreSQL schema.
The original checkout supplied the provider key through an in-memory child environment.
The checks did not copy or print the key.
GitHub access and remote resolution were disabled.
The event was synthetic.
No check approved a recovery plan or sent an Airflow write.

The first check reserved one request.
Its incident ID is `631b0439-96fe-4bfb-bd0a-22287625fbeb`.
Its call ID is `cb20941c28634236b73b5aed54970cc5`.
The check stopped with `AttributeError` before the ledger received a response status.
The ledger keeps `status=unknown` and `usage_known=false`.
The original reservation remains unchanged.

An offline response with a JSON array reproduced the same error.
This result suggests a response-shape failure in the first live check.
The first response body was not saved.
The reproduction does not establish the first live response body or HTTP status.

The authorized follow-up check ran after the first investigation time limit expired.
The follow-up used `--max-requests 3`.
This limit kept both checks within four requests in total.
The follow-up incident ID is `cae21c82-8e90-4af6-8562-9fb5f96018ea`.
Its call ID is `590f687c904f4ea7924e4e439bde38a1`.
Google returned HTTP 503.
The ledger keeps the HTTP status and `status=unknown`.
The provider returned no token usage.
The actual cost remains unknown.
The reservation is `0.00000000` under the configured free Gemma price.
This reservation does not establish token usage.

Both checks used two requests in total.
The follow-up used one model request and zero evidence calls.
Neither check produced an evidence result or a typed final assessment.
The provider is unavailable for this check.
The final assessment and live tool cycle remain unverified.
No further provider check ran after HTTP 503.

The checks used these package versions.

| Package | Version |
| --- | --- |
| `llama-index-core` | `0.14.26` |
| `llama-index-llms-openai-like` | `0.9.0` |
| `llama-index-llms-openai` | `0.9.0` |
| `openai` | `3.60.0` |

## Check limits

These checks did not test live Airflow reads, live Airflow writes, or live callback delivery.
They did not verify a live model tool result or a final assessment.
The official ASD-STE100 reference and FAQ returned HTTP 403.
This document does not claim full ASD-STE100 conformity.
