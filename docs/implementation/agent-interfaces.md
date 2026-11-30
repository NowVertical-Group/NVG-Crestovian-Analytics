# Agent interfaces

`AgentRunner` in `app/agent_runtime.py` owns each investigation.
Its constructor accepts a `Worker`, an evidence backend, and an optional HTTP transport.
Tests can supply these boundary clients.
Use `transport=httpx.MockTransport(...)` for offline model checks.
Use `resolver_transport=httpx.MockTransport(...)` for offline resolver checks.
Production model transmission is enabled for the bounded runtime data approved on 30 November 2026.
The runner sends requests to the configured OpenAI-compatible endpoint.
Set `LLM_API_KEY`, `LLM_BASE_URL`, and `LLM_MODEL` in `.env`.
Phoenix traces remain local.
See [the provider client record](issues/02c-openrouter.md) for provider configuration and check results.

`await runner.triage(event, incident_id, background=False)` returns `TriageDecision`.
The public route uses `background=False`.
`await runner.resolve(request, incident_id)` returns `RecoveryPlan`.
The caller stores the plan with `Worker.create_plan`.
Neither method executes a recovery operation.
Resolution calls `backend.resolve_target(request)` in a thread before the investigation.
Resolution calls `backend.prepare_plan(request, incident_id, assessment)` in a thread after the investigation.
Both backend methods are synchronous.
The adapter is the only component that constructs executable operations and live preconditions.
The model returns an `AgentAssessment` with action, reasoning, confidence, cause, evidence references, and missing evidence.
A model veto preserves the proposed operations in a non-executable plan.

The evidence backend has one asynchronous method.
Use `await backend.inspect(kind, target, as_of=timestamp, options=options)`.
`target` is an `ActionTarget` or `None`.
The method returns a JSON object.
The supported `kind` values are `logs`, `task_state`, `configuration`, and `schema`.
Logs use `options` with `task_ids`, `try_numbers`, `line_count`, `cursor`, and `character_limit`.
The permitted `line_count` values are 3, 5, and 7.
Configuration reads use the permitted `web_analytics_user_column` setting.
Schema reads are read-only.
No agent tool has an execution client.

Evidence responses must identify `source`, `observed_at`, and `data`.
Use `available=False` and `reason` when a read cannot complete.
Use `truncated` and `next_cursor` for a partial log response.
Log data contains `segments`.
Each segment identifies its task and attempt.
Each segment has `lines`, `cursor`, `next_cursor`, and `source_truncated`.
The cursor is a line offset backwards from the end of the bounded source.
The backend limits all segment text to 4,000 characters.
The runner rejects an excessive response and does not invent a continuation cursor.
Live evidence is an observation, not proof that an approved write succeeded.
The runner removes credentials before it sends or exports evidence.

Ticket 04 supplies the private resolution-service URL.
Only background triage can call that service for a specific configuration or schema question.
Retry-only assessments do not call it.
Public triage has no delegation tool.
The resolver URL is limited to local hosts or the private `resolver` host on port 8001.
The fixed route is `/resolve`.
HTTP redirects are disabled.

Both agents have `read_evidence`, `read_evidence_batch`, and `record_assessment`.
The batch tool reads at most three evidence kinds.
Each read uses one evidence call.
Triage reads catalog, history, attempts, logs, local source, and task state.
Resolution also reads configuration and schema.
Only background triage has `ask_resolution_question`.
GitHub history is optional and is not enabled in this checkpoint.
Local source is not proof of the deployed source version.
An exact target uses live run history as of the event time.
An event without an exact target uses an explicit sample-data source.
The tools preserve unknown same-run attempt history as `None`.

The worker stores each bounded, redacted evidence result as `agent_evidence` activity.
Model activity identifies each reserved request and its usage.
Manual spans use the incident ID as their session ID.
Model spans cover request latency and lost responses.
Phoenix shows only agent, tool, and model spans, with their redacted inputs and outputs.
Both HTTP services disable FastAPI request spans with `telemetry={'tracing': False}`.
No automatic raw-body trace exporter is installed.
The Phoenix exporter accepts only a local HTTP collector on port 6006 at `/v1/traces`.
