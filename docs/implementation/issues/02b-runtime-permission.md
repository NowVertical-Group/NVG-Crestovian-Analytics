---
id: 02b
status: open
blocked_by: [02]
permission: pending
---
# Google runtime activation

Automatic approval review blocked production model transmission.
The earlier Google permission covered the audit payload.
It did not cover incident evidence from the running agents.
The user now has a question for this specific data and destination.
Do not infer permission from elapsed time.

The review-only patch is `/private/tmp/nvg-agent-runtime-proposed.patch`.
The data list is `/private/tmp/nvg-agent-runtime-egress.md`.
The destination is `https://generativelanguage.googleapis.com/v1beta/openai/chat/completions`.
The model stays as configured.
The patch keeps endpoint, content, request, tool, time, and cost limits.
Phoenix remains local.

The offline agent implementation uses `httpx.MockTransport` for tests.
It does not send production requests.
Service and dashboard wiring can use those completed interfaces.
This separate ticket keeps the permission boundary visible.

After explicit permission, apply the reviewed activation change.
Run a bounded provider check through the production runner.
Keep each request in the PostgreSQL budget ledger.
Report an unavailable provider or an unverified final response.
Do not silently change the model or price tier.
Close this ticket only after activation and its checks are recorded.
If the user declines, record the offline scope and its limits.
