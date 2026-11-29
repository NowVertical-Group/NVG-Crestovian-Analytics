# SYNQ: tools for data incident investigation

Source: [Building AI Agents for Data Engineering](https://synq.io/blog/ai-agents-in-data-engineering), 24 June 2025.

## Features described in the article

| Feature | Why SYNQ uses it |
| --- | --- |
| Tools combine API responses into focused results. | Raw API responses contain unnecessary data that increases cost and can confuse the model. |
| The agent follows data dependencies, code changes, and past incidents. | A failure can start upstream from the reported problem. |
| Code controls routine steps. The model selects investigation steps. | This combination limits unnecessary model decisions and permits investigation of unexpected failures. |
| Code generates SQL from profiling, sampling, or segmentation parameters. | This approach reduces errors and permits query review without unrestricted model-generated SQL. |

## Proposed use in this repository

- Add focused tools for logs, DAG source, configuration, schema, and run history.
- Return bounded log sections with task, run, attempt, and line identifiers.
- For `web_analytics`, compare `web_analytics_user_column` with the table schema before proposing a change.
- Use a fixed workflow for known checks. Let the model request more evidence for unresolved cases.

These are design proposals. They do not require separate agent services.
