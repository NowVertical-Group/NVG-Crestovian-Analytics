# Local decision tracker

This directory contains the local Markdown tracker for the agent design.
Start with [Agent design for triage and resolution](issues/agent-design-map.md).
Use [Improve agent context and investigation](issues/agent-investigation-map.md) for the current context and investigation design.

## Wayfinding operations

Each file in `issues/` is one issue. Its `id` is permanent.
The `title` is its display name. Use the title in links.
The `labels` field identifies the map or ticket type.
Only `wayfinder:` labels are permitted.

Use `parent` to identify a child issue.
Use `blocked_by` to identify prerequisite issues.
This local tracker has no native dependency service.
The metadata records its dependencies.

The frontier contains open child issues with no assignee and no open prerequisites.
Read issue metadata to find the frontier.
Set `assignee` before work on a ticket starts.

Keep the question in the ticket body.
On resolution, append a `Resolution comment` section.
Then set `status` to `closed`.
Add a named link and a short result to the map.
Keep the full answer in the ticket.

Closed tickets contain agreed decisions.
Recommendations in open tickets remain proposals unless a discussion comment records a user decision.

## Writing reference

Use [ASD-STE100 Issue 9](https://www.asd-ste100.org/assets/files/ASD-STE100_ISSUE9.pdf) for writing rules and dictionary checks.
The [official FAQ](https://asd-ste100.org/STE_faq.html) identifies Issue 9 as current.
These notes have not had a complete vocabulary and rule review.
