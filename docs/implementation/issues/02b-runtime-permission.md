---
id: 02b
status: closed
blocked_by: [02]
permission: approved
---
# Google runtime activation

The user approved the runtime data and Google destination on 30 November 2026.
The approval covers credential-redacted incident fields and bounded evidence.
The evidence includes catalog policy, prior runs, task attempts, logs, DAG source, task state, permitted settings, and table schema.
The destination is `https://generativelanguage.googleapis.com/v1beta/openai/chat/completions`.
The model remains `gemma-4-31b-it`.
Phoenix remains local.

The runner now checks the provider destination and price before an investigation.
The runner no longer requires `httpx.MockTransport`.
The runner keeps the endpoint, redaction, signature, request, tool, time, and cost controls.
Each request has a 24,000-byte input limit and a 2,048-token output limit.
Each agent has a four-request limit for one incident.
Each transmitted request first reserves cost in PostgreSQL.
The runner does not use automatic provider retries.

The provider check returned HTTP 503 after a response-handling correction.
The ledger keeps the HTTP status and unknown usage.
The final assessment remains unverified.
See [the check record](../results/02b-runtime.md) for the tests and limits.
The implementation is merged into `codex/agent-mvp`.
All 88 combined offline tests passed with PostgreSQL.
Ticket 02b closes runtime activation and the bounded provider check.
Complete live provider compatibility remains unverified.
Ticket 05 records the remaining validation work.
