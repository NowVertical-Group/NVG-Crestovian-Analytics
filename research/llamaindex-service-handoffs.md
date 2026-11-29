# LlamaIndex communication between agent services

Reviewed: 2026-11-29. Sources are current official documentation and `main` source files.
These sources can change. This note does not verify a selected package version.

## Verified behavior

`FunctionAgent` provides a function and tool calling agent.
`AgentWorkflow` manages several agents and their handoffs.
The official guide also describes an orchestrator agent pattern.
In that pattern, one agent selects another agent through a tool.
The tool returns its result to the calling agent.
[Source: multi-agent patterns](https://developers.llamaindex.ai/python/framework/understanding/agent/multi_agent/).

The native `AgentWorkflow` constructor accepts `agents: List[BaseWorkflowAgent]`.
It stores these objects in a dictionary with each agent name as the key.
The workflow calls the selected object in the same process.
The `agents` parameter does not accept remote endpoint URLs.

`can_handoff_to` contains agent names.
The application must configure the permitted target names for the selected package version.
The built-in `handoff` tool checks the target and sets `next_agent` in `Context`.
It does not send an HTTP request.
The workflow shares memory and state through its local `Context`.
[Source: native handoff and workflow implementation](https://github.com/run-llama/llama_index/blob/main/llama-index-core/llama_index/core/agent/workflow/multi_agent_workflow.py).

`FunctionTool.from_defaults(async_fn=...)` can expose an asynchronous Python function as a tool.
The function can contain an HTTP call to another service.
The application must supply that HTTP code.
[Source: FunctionTool implementation](https://github.com/run-llama/llama_index/blob/main/llama-index-core/llama_index/core/tools/function_tool.py).

Inference: a tool that calls the resolution agent over HTTP implements the agent-as-tool pattern.
It is not the native peer handoff mechanism.
The triage agent still selects the call through the LlamaIndex agent loop.
The worker does not need to select the next agent.
[Source for the pattern distinction](https://developers.llamaindex.ai/python/framework/understanding/agent/multi_agent/).

## Remote workflow support

`WorkflowServer` exposes registered workflows through HTTP.
[Source: workflow server](https://developers.llamaindex.ai/python/llamaagents/workflows/deployment/).

`WorkflowClient` is available from `llama_agents.client` in `llama-agents-client`.
It supports synchronous completion, background runs, event streams, and `send_event`.
It calls a `WorkflowServer` API.
It does not make an arbitrary `/resolve` route a native `AgentWorkflow` peer.
[Source: Python client](https://developers.llamaindex.ai/python/llamaagents/workflows/client/).

Inference: native handoff to a remote service needs a local agent object to represent that service.
A local delegate `FunctionAgent` with an HTTP tool is one possible adapter.
That option adds a local agent to the two service agents.
A custom `BaseWorkflowAgent` adapter is another possible design.
It must implement `take_step`, `handle_tool_call_results`, and `finalize`.
Thus, an extra local LLM decision is not an inherent requirement.
No direct URL registration exists in the reviewed native constructor.
[Sources: agent interface](https://github.com/run-llama/llama_index/blob/main/llama-index-core/llama_index/core/agent/workflow/base_agent.py), [workflow constructor](https://github.com/run-llama/llama_index/blob/main/llama-index-core/llama_index/core/agent/workflow/multi_agent_workflow.py).

## Recommended minimum design

This section is a design recommendation.
It is not a built-in LlamaIndex service topology.

1. Run the triage `FunctionAgent` in the triage service.
2. Keep its public `/triage` route.
3. Keep its `/resolve` route as a proxy to the resolution service.
4. Give the triage agent a `resolve_incident` tool in flows that permit delegation.
5. Let that tool call the resolution service's actual `/resolve` route.
6. Run the resolution `FunctionAgent` in the resolution service.
7. Return a structured resolution result to the triage agent.
8. Return the result through the incident workflow that made the request.

The agreed delegation scope is recorded in [Define endpoint contracts and incident identity](../docs/wayfinder/issues/endpoint-contracts.md).
The remote service must enforce approval before every remedial write in either flow.

Use one HTTP helper for the proxy and the tool.
The tool can call the remote service directly through that helper.
It does not need an HTTP call back into its own service.
Use `WorkflowClient` instead if the resolution service exposes `WorkflowServer` routes.
Do not add a local delegate agent unless native peer handoff is a firm requirement.

Send an explicit request between services.
Include `incident_id`, the task, and the required evidence or summary.
Do not assume that HTTP transfers the local workflow `Context`.
Keep the durable incident record in Postgres.
Store approval decisions and operation results in that record.
Check approval in the service that performs each controlled action.
Use an operation identifier to prevent duplicate writes after a retry.

Workflow context and durable business records serve different purposes.
The documentation distinguishes workflow runtime state from chat memory.
[Source: memory and workflow context](https://developers.llamaindex.ai/python/framework/module_guides/deploying/agents/memory/).
The documented snapshot resume mechanism can repeat an interrupted step.
It requires side effects that are safe to repeat.
Native handoffs alone do not establish durable approvals or exactly-once writes.
[Source: durable workflows](https://developers.llamaindex.ai/python/llamaagents/workflows/durable_workflows/).
