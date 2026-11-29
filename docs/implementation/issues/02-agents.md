---
id: 02
status: open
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
