---
id: 06
status: open
blocked_by: [02b]
---
# Preserve structured model context

Fix credential redaction for JSON-encoded message content.
Preserve structural keys such as airflow_instance.
Continue to remove credential values and private provider fields.
Use a public agent-runner transport test that reads actual request stream bytes.
Run a failed test before the fix.
Keep request limits, pricing, signatures, and approval checks.
Do not make live provider requests.
