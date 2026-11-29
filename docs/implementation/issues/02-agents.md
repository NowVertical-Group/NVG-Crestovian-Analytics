---
id: 02
status: implemented-offline
blocked_by: [01]
---
# Agents and evidence tools

Implement two LlamaIndex FunctionAgent configurations.
Use the root `agents/` layout in AGENTS.md.
Keep prompts in separate files.
Use one shared tools.py file.

Use the core contracts, store, and policy checks.
Bound model calls, evidence calls, elapsed time, and context size.
Validate model output with typed contracts.
Do not use keyword parsing as a fallback.
Route each provider request through the shared budget ledger.
Disable hidden provider retries.
Record token use and preserve unknown usage.
Remove credentials before model calls and trace export.
Link Phoenix agent, model, and tool spans to the incident.

Provide tools for catalog policy, event-time history, same-run attempts, bounded multi-log reads, local DAG source, live task state, permitted configuration, and read-only schema.
Use a backend interface so the Airflow ticket can connect these tools.
Only background triage can delegate a specific configuration or schema question to the remote resolution service.
The public triage request is assessment only.
Retry-only triage does not delegate automatically.
GitHub history is optional and read-only.

Test a real tool request, tool result, and typed final response with the configured model and pinned dependencies.
Do not silently switch models or price tiers.
Add a repeatable provider smoke command.
Do not export credentials or raw secret-bearing evidence.

## Offline checkpoint

The offline implementation uses `FunctionAgent` and typed final tools.
The PostgreSQL ledger limits each agent to four model requests and eight evidence reads for one incident.
The time limit is 120 seconds across worker restarts.
Batch tools reuse the single evidence reader.
Triage cannot read private configuration or schema.
Only background triage can send a specific question to the private resolver.
The Airflow adapter remains the only executable-plan builder.
Model uncertainty prevents execution and preserves the proposed operations for manual review.

Production model requests remain disabled pending explicit payload approval.
The runner currently requires `httpx.MockTransport`.
The activation patch and payload note are review-only files in `/private/tmp/`.
Ticket 02 remains open until activation and the separate provider check complete.
The earlier four-request provider probe remains exhausted.
It did not verify a final typed decision.

Use this command for the repeatable offline provider check.
Use a new case ID for a new check.
Reuse the same case ID to retain the existing limits.

```sh
uv run python -m scripts.provider_smoke --offline --case-id offline-20261130
```

The command uses the separate PostgreSQL schema `provider_smoke`.
It does not clear prior reservations.
The live command uses the same module without `--offline`.
Do not run the live command until payload approval is recorded.
The model, provider, and price tier must remain unchanged.

The local checks use sample data and HTTP provider substitutes.
All 44 tests passed with `.venv/bin/python -m pytest -p no:cacheprovider tests -q --disable-warnings`.
After the integration merge, all 74 combined tests passed with the same command.
The offline smoke command also passed with a new case ID.
These checks do not prove live Airflow or provider compatibility.
The official STE reference and FAQ returned HTTP 403.
This document does not claim full ASD-STE100 conformity.
