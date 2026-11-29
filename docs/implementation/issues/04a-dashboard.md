---
id: 04a
status: closed
blocked_by: [01]
---
# Dashboard

Build the local dashboard with plain HTML, CSS, and JavaScript in app/static/.
Use the shared incident and plan contracts.
Do not add a frontend framework.
The services ticket connects the API routes.

Show live incidents, activity, evidence, prior attempts, plans, approval records, and operation results.
Show the complete action target and exact planned changes.
Keep successful tasks outside the plan visible when evidence contains them.
Provide Prepare recovery plan, Save for manual review, Reject plan, and Approve and execute.
Only show execution controls for supported plans.
Require the reviewer name before approval.
Remember the name in browser localStorage under Settings.
Do not infer an approval from a saved plan.
Do not display a retry as complete until recovery is verified.

Use GET /incidents and GET /incidents/{incident_id} for the shared worker records.
Use GET /budget for the UTC budget totals.
Use POST /resolve to prepare a plan with incident_id, dag_id, task_id, and target.
Use POST /plans/{plan_id}/save with version.
Use POST /plans/{plan_id}/approve with version and reviewer_name.
Use POST /plans/{plan_id}/reject with version.
Check HTTP errors and show the server message as text.
Poll for current records without losing the selected incident or form focus.
Use textContent for evidence and model output.
Support keyboard navigation and narrow screens.

Test the actual dashboard in a browser after the service routes are connected.
Do not change service routes, Python code, dependencies, or the execution worker in this ticket.

## Result

The dashboard uses plain HTML, CSS, and JavaScript in `app/static/`.
It shows incidents, targets, stored plans, evidence, activity, approval records, and operation results.
Each operation shows its target and its expected state or setting value.
Setting values use quotes to preserve empty values and spaces.
The dashboard keeps successful task evidence visible outside the selected task set.

Each plan action sends the displayed stored version.
Only **Approve and execute** sends an approval request.
**Settings** stores **Reviewer name** in browser localStorage.
Approval records show the reviewer name returned by the server.
A later name change does not change that record.
The dashboard polls at two-second intervals.
The dashboard preserves the selected incident and focused controls.
A newer plan version disables the old version's controls.

## Checks

- `node --check app/static/dashboard.js` passed.
- `git diff --check` passed.
- A local HTTP fixture and isolated headless Chrome checked the dashboard.
- The browser checked exact prepare, save, and approval request bodies.
- The browser checked keyboard activation of **Save for manual review**.
- The browser checked the reviewer requirement and stored approval name.
- The browser checked literal HTML text in evidence and server errors.
- The browser checked the manual plan execution restriction.
- The browser checked an unknown operation result.
- The browser checked selection, scroll position, and form focus during polling.
- The browser checked that a new version disables the focused old approval control.
- The browser checked a 390-pixel viewport with no horizontal overflow.
- Desktop and narrow-screen images received a visual check.

These browser checks used sample API records.
They did not check the service routes, live Airflow, model calls, or recovery.
Ticket 04 must check the dashboard after it connects the service routes.
The integration branch `codex/agent-mvp` contains this implementation.
Merge commit `9f782b4` added the dashboard without conflicts.
The integration checks passed on 30 November 2026.
`node --check app/static/dashboard.js` and `git diff --check` passed after the merge.
The merge did not change the dashboard code.
The sample API browser checks did not require another run.

The official ASD-STE100 PDF and FAQ returned HTTP 403 during this work.
These notes do not claim full vocabulary and rule conformity.
