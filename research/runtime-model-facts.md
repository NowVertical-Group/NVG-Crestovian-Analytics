# Runtime model facts

Reviewed: 2026-11-30.
This note uses current Google documentation and LlamaIndex source files on `main`.
These sources can change.
The review did not test a provider or a selected LlamaIndex package version.

## Research baseline before runtime implementation

The repository keeps the provider configuration in environment variables.
`.env.example` sets `LLM_MODEL=gemma-4-31b-it`.
It sets `LLM_BASE_URL=https://generativelanguage.googleapis.com/v1beta/openai`.
The research baseline did not declare a LlamaIndex dependency.
The runtime now pins LlamaIndex packages in `pyproject.toml`.
See [the runtime check record](../docs/implementation/results/02b-runtime.md).
The review did not read `.env` or credentials.

## Gemma API tools

Google lists `gemma-4-31b-it` and `gemma-4-26b-a4b-it` as hosted Gemma 4 models.
The current Gemma API guide documents native function declarations in `GenerateContentConfig.tools`.
Its example reads structured calls from `response.function_calls`.
The example uses `gemma-4-26b-a4b-it`.
The page offers both hosted sizes through its model selector.
This is API tool support, rather than a request for function-shaped text.
[Source: Gemma on the Gemini API](https://gemma.ai/deployment/gemini-api/#function-calling).

The separate Gemma prompt guide describes special tokens for tool definitions, calls, and results.
Those model tokens alone do not establish support for an API `tools` field.
[Source: Gemma prompt format](https://gemma.ai/get-started/prompt-formatting/#function-calling).

Google's OpenAI compatibility guide documents the `/v1beta/openai/` endpoint and function calls through `tools`.
The guide describes Gemini models.
The reviewed guide does not name Gemma.
[Source: OpenAI compatibility](https://aistudio.google.com/docs/openai#function-calling).

Unknown: the reviewed sources do not explicitly confirm the complete Gemma 31B tool cycle through this OpenAI endpoint.
They do not establish that this exact setting works with LlamaIndex `FunctionAgent`.
The review also found no basis to claim that this combination is unsupported.
A provider test must check a tool declaration, a returned tool call, and a subsequent tool result.

## LlamaIndex adapter requirements

`FunctionAgent` checks `llm.metadata.is_function_calling_model`.
It raises `ValueError` when that value is false.
It calls `achat_with_tools` or `astream_chat_with_tools`.
It reads tool selections through `get_tool_calls_from_response`.
Plain function text does not meet this interface by itself.
[Source: FunctionAgent implementation](https://github.com/run-llama/llama_index/blob/main/llama-index-core/llama_index/core/agent/workflow/function_agent.py).

`OpenAILike` supports providers with an OpenAI-compatible API.
Its package is `llama-index-llms-openai-like`.
Its import is `from llama_index.llms.openai_like import OpenAILike`.
The adapter accepts `model`, `api_base`, and `api_key`.
Use `is_chat_model=True` for the Chat Completions endpoint.
Use `is_function_calling_model=True` only when the provider supports API tools.
Both flags default to false.
The adapter copies these flags into its metadata.
The function flag does not add tool support to the provider.
Set `context_window` and `max_tokens` for the selected provider's limits.
[Source: OpenAILike implementation](https://github.com/run-llama/llama_index/blob/main/llama-index-integrations/llms/llama-index-llms-openai-like/llama_index/llms/openai_like/base.py).

Unknown: this review did not select package versions or verify their combined behavior.
The current implementation is evidence for the required interface.
It is not a compatibility test for the repository.

## Published Google prices

The following prices apply to the Gemini Developer API.
Paid rates are USD per one million tokens.

| Model | Free input and output | Paid standard input | Paid standard output |
| --- | --- | --- | --- |
| `gemma-4-31b-it` | Free under the Gemma 4 table | Not available | Not available |
| `gemini-3-flash-preview` | Free | $0.50 for text, image, or video. $1.00 for audio. | $3.00, including thinking tokens |

Gemini 3 Flash Preview batch rates are $0.25 for text, image, or video input.
Audio input costs $0.50.
Batch output costs $1.50, including thinking tokens.
These batch rates do not describe an interactive agent request.
Google lists free-tier data use for product improvement.
Google lists no such use for the paid tier.
The Gemma table does not publish a paid token rate.
[Source: Google API pricing](https://aistudio.google.com/docs/pricing#gemma-4), [Gemini 3 Flash Preview prices](https://aistudio.google.com/docs/pricing#gemini-3-flash-preview).

Google currently lists no announced shutdown date for `gemini-3-flash-preview`.
The model remains in the preview section.
[Source: model deprecations](https://aistudio.google.com/docs/deprecations#gemini-3-preview-models).

Rate limits depend on the model and the project tier.
Google applies more restrictive limits to preview models.
Google does not guarantee the stated capacity.
Unknown: this review did not inspect the project's access, quota, billing tier, or regional availability.
[Source: API rate limits](https://aistudio.google.com/docs/rate-limits).

## Implementation implications

Keep the provider and model configurable.
Do not treat a model name or the adapter flag as proof of API tool support.
The current Gemma setting needs a compatibility check before a native-tool agent depends on it.
That check must use the selected endpoint, model, and package versions.
This note does not select a model.
