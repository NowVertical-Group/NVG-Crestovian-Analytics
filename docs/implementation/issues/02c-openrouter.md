---
id: 02c
status: implemented, checks pending
blocked_by: [02b]
permission: approved by user request on 30 November 2026
---
# Configurable LlamaIndex client

The user selected OpenRouter as the default model provider.
The user will set its API key in `LLM_API_KEY` in the local `.env` file.
The user can select another OpenAI-compatible endpoint with `LLM_BASE_URL`.
The user can select its model with `LLM_MODEL`.
This change sends the previously approved bounded incident data to the selected endpoint.

The default endpoint is `https://openrouter.ai/api/v1`.
The default model is `deepseek/deepseek-v4.1-flash-1017`.
Google remains available through `https://generativelanguage.googleapis.com/v1beta/openai`.
Other OpenAI-compatible endpoints need explicit prices in the existing price override settings.
OpenRouter lists tool-call support for this model.
The default reservation uses $0.60 per million input tokens and $2.40 per million output tokens.
The cap matches the highest listed provider prices for this model on 30 November 2026.
The runner applies the same cap to OpenRouter routing.
See the [OpenRouter model page](https://openrouter.ai/deepseek/deepseek-v4.1-flash-1017).
See [OpenRouter provider routing](https://openrouter.ai/docs/guides/routing/provider-selection).

The runner keeps its request, redaction, budget, and response checks.
It creates the LlamaIndex client through `app/llm_client.py`.
The synthetic provider check passed on 30 November 2026.
The check used `baidu/ernie-5.5-flash-preview:free` through OpenRouter.
The agent completed three tool-cycle requests and returned a validated assessment.
OpenRouter reported zero cost for each request.
The ledger settled each request at zero cost.
The agent escalated because the synthetic event had no live Airflow logs, attempt history, or task state.
The check did not verify live Airflow access or other models.

Twenty settings and pricing tests passed.
Three focused runtime integration tests passed with local PostgreSQL.
