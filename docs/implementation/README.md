# MVP implementation tracker

The user authorized implementation on 30 November 2026.
Use `feature/pipeline-triage-agents` as the integration branch.
Earlier ticket results name the original local branch.
The user requested the new branch name before the first push.
Use [the implementation brief](../wayfinder/implementation-brief.md) as the spec.
Use [AGENTS.md](../../AGENTS.md) for file layout and code rules.
The earlier decision tracker remains a decision record.
This tracker records code work.

## Tickets

| Ticket | Prerequisites | Result |
| --- | --- | --- |
| [Core state and policy](issues/01-core.md) | None | Closed. Merged into `codex/agent-mvp`. All 40 core and triage tests passed. |
| [Agents and evidence tools](issues/02-agents.md) | 01 | Closed for offline implementation. Merged into `codex/agent-mvp`. All 74 tests and the offline provider check passed with PostgreSQL. Ticket 02b closed runtime activation. Live provider compatibility remains unverified. |
| [Google runtime activation](issues/02b-runtime-permission.md) | 02, explicit permission | Closed for approved runtime activation. Merged into `codex/agent-mvp`. All 88 combined offline tests passed with PostgreSQL. Google returned HTTP 503. Live provider compatibility remains unverified. |
| [Airflow events and execution](issues/03-airflow.md) | 01 | Closed. Merged into `codex/agent-mvp`. All 70 tests passed with PostgreSQL. Live callback delivery and approved recovery checks remain open. |
| [Dashboard](issues/04a-dashboard.md) | 01 | Closed. Merged into `codex/agent-mvp`. Sample API browser checks passed. Ticket 04 must check the service routes. |
| [Services and dashboard](issues/04-services.md) | 02, 03, 04a | Closed. Merged into `codex/agent-mvp`. All 80 combined tests passed with PostgreSQL and external service substitutes. The actual FastAPI browser check passed with an isolated PostgreSQL schema. Live provider and recovery checks remain open. |
| [Local deployment](issues/04c-deployment.md) | 02, 03 | Closed for configuration and image build checks. Merged into `codex/agent-mvp`. Root environment preservation, Compose syntax, and helper fixtures passed. Ticket 05 must complete full startup and live checks after ticket 04 merges. |
| [Evaluation and test guide](issues/05-validation.md) | 04, 04c | Closed for the agreed offline scope. All 92 tests passed with PostgreSQL. The offline evaluation passed nine policy cases and eight operational stage tests. Manual startup later passed, but the provider returned HTTP 503. Code changes after ticket closure passed 36 focused tests and still need live verification. See [the check result](results/05-validation.md) and [the manual run update](issues/05-validation.md#manual-run-update). |
| [Context redaction fix](issues/06-context-fix.md) | 02b | Closed. Merged into `feature/pipeline-triage-agents`. All 22 agent tests and all 89 offline tests passed with local PostgreSQL. See [the check result](results/06-context-fix.md). |
| [Interview decisions](issues/07-interview-decisions.md) | 04, 04c, 02b | Closed. Merged into `feature/pipeline-triage-agents`. All 51 relative file references resolve to existing files. See [the check result](results/07-interview-decisions.md). |
| [Configurable LlamaIndex client](issues/02c-openrouter.md) | 02b | Implemented. Twenty settings and pricing tests passed. Three runtime integration tests passed with local PostgreSQL. A synthetic OpenRouter check completed three tool-cycle requests with the configured free model. Live Airflow access remains unverified. |

Close each ticket after its code passes the required checks and merges into the integration branch.
Keep worktree branches separate.
Keep credentials and `.audit/` files out of commits.

## Agreed test interfaces

The user approved these interfaces on 30 November 2026.

- HTTP routes check triage, plans, and approval behavior.
- The worker checks native retries, duplicate events, and recovery.
- The Airflow adapter checks the exact tasks and settings that can change.
- The agent runner checks tool calls, output validation, and cost limits.

Use external service substitutes in sample-data tests.
Use real PostgreSQL for transaction and concurrency checks.
Run live Airflow and model checks separately.
Record each check result and its limits.
