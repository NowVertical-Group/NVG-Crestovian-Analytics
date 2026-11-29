---
id: 04a
status: open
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
