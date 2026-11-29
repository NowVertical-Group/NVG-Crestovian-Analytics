---
id: action-controls
title: Define action policy and recovery verification
status: closed
labels: ["wayfinder:grilling"]
parent: agent-design-map
assignee: ratniel
blocked_by: [agent-boundaries]
---

## Question

When may the system retry, skip, repair, or escalate?
Define policy precedence, replay safety, deadlines, and the relation to native Airflow retries.
Decide which writes require approval.
Define repair scope, validation, and reversal.
Define duplicate prevention, current-state checks, and reconciliation after a write timeout.
Define when investigation must stop.
Separate an accepted retry from verified recovery.
Separate an escalation decision from notification delivery.
Review the proposed retry-count and report-cutoff conventions in the evaluation specifications.

## Discussion comment

User response on 29 November 2026:

Require human approval for every remedial write made by this system.
This includes retries, configuration changes, and DAG patches.
Automatic investigation and action proposals can proceed before approval.
The executor must check approval before it writes.

Approval scope, expiry, and behavior after changed evidence remain open.
The relation to native Airflow retries remains part of this ticket.
The earlier task-level corruption safeguard remains in the design.

The assignment asks for autonomous handling of routine failures.
Requiring approval for every remedial write limits autonomous remediation.
The submission must explain that user-selected limit.

## Routing consequence

The user selected configuration and schema checks as automatic investigation-delegation conditions.
Define how a retry-only recommendation reaches resolution planning under that restriction.
Direct `/resolve` must still support the assignment's transient-failure cases.
A human request to prepare a retry plan is one proposed route.
Its exact API and approval flow remain open.

## Native retry routing

The user selected deterministic handling while native retries remain.
Only exhausted failures need the automatic `POST /triage` path.
Known urgent policy escalation must still occur through code before exhaustion when required.
This does not authorize cancellation of native retries or another remedial write.
Human approval remains required for this system's remedial writes.

## Final question round context

The exact target composition and human entry to retry-only planning are now selected.
See [Define endpoint contracts and incident identity](endpoint-contracts.md).
The exact tool signatures are not prerequisites for deciding approval policy.
This ticket now depends on the settled agent boundaries.

The next questions concern approval-triggered execution, whole-plan approval, and the additional native retry allowance after a repair.
The proposed approval route is `POST /plans/{plan_id}/approve`.
The proposed implementation stores approval and queues one execution of the stored plan.
The proposed approval scope covers the displayed operations and task set.
The proposed validity period is 30 minutes, subject to revalidation of unexpected changes.
The proposed recovery allowance is one additional native retry cycle after a verified repair or demonstrated upstream recovery.
These proposals await user answers.

## Approval decisions

User answers on 30 November 2026:

Approval queues execution of the stored plan.
Use `POST /plans/{plan_id}/approve` to store the approver and plan version in PostgreSQL.
The worker resumes that stored plan.
Repeated approval requests return the recorded state instead of creating another execution job.
External action reconciliation remains a separate requirement.

One approval covers the complete displayed plan and its exact task set.
The plan can include a configuration repair and recovery of identified failed or upstream-failed tasks in the same run.
Preserve successful tasks outside that selected recovery set.
Show each remedial operation before approval.
Unused approval expires after 30 minutes.
Unexpected state or configuration changes that invalidate the plan require fresh approval.

The user did not approve the proposed additional native retry cycle.
The user stated that native retry cycles must be respected and asked what Airflow clearing means.
The recovery retry allowance remains open pending that explanation.
No new retry permission is inferred from approval of the plan mechanism.

## Approved recovery rerun decision

The user accepted the clarified recovery rerun on 30 November 2026.

After a verified repair or confirmed upstream recovery, an approved plan can rerun the identified tasks.
Use the task's configured native retry settings for that recovery.
Do not interrupt a native retry cycle or change its retry settings to force a single execution attempt.
The plan identifies the selected task set and its possible retry allowance before approval.

Permit one approved recovery rerun under that plan.
If the recovery also exhausts its retries, escalate instead of clearing the tasks again automatically.
Corruption and deadline prohibitions remain applicable.
This decision supersedes the earlier pending status for the additional recovery retry allowance.

## Reliability question

The next question proposes a durable operation record before each remedial write and one active executor per target.
Duplicates and restarted workers would reuse that record.
An uncertain write outcome would require reconciliation against Airflow before another write.
If the outcome remains unknown, the proposed behavior is escalation without automatic resubmission.
This proposal awaits the user's answer.

The user requested a plain-language explanation before answering the reliability question.
The next question uses a lost Airflow response as the example.
No reliability proposal is approved by that clarification request.

## Lost-response decision

User answer on 30 November 2026:

After an Airflow response is lost, check whether the requested operation already took effect before sending another write.
If the result remains unknown, stop and show `Needs review`.
Do not repeat a recovery request merely because its response was lost.
Do not claim successful execution or recovery from an unknown result.

Keep a PostgreSQL request record so a restarted worker retains the request and its observed result.
Reuse the record for duplicate requests.
Serialize writes for the same task instance across observed attempts and plan versions.
This implements the accepted check-first behavior without expanding the approved plan.

## Repair scope question

The proposed MVP repair scope is permitted Airflow Variables and local DAG files under `airflow/dags/`.
The proposed plan shows the exact change and validates it before a task rerun.
Schema checks would remain read-only.
Database migrations and other unsupported repairs would require human handling.
The user has not yet answered this scope question.

The user asked whether code and configuration changes need a pull request.
The user requested an option to save the triage result and plan for manual handling.
That save option is recorded in [Define endpoint contracts and incident identity](endpoint-contracts.md).
It does not select automatic DAG editing.

The revised proposal permits approved live Airflow setting changes and task reruns.
DAG and business-code changes would remain proposed changes for a human to review and apply.
Approved local DAG editing is the alternative.
This repair write scope still awaits the user's answer.

## Manual code handling decision

User answer on 30 November 2026:

The MVP can apply approved live Airflow settings and rerun the identified tasks.
DAG and business-code changes remain for a human to review and apply through a pull request.
The agent does not edit code or open a pull request automatically.
Database schema checks remain read-only.
Other unsupported changes require manual handling.

The reviewer can save the triage result and resolution plan without execution.
The execution option applies only to supported operations in a valid approved plan.
This decision supersedes the earlier proposal for approved local DAG editing.

## Local reviewer question

The proposed local MVP records the reviewer's entered name, approval time, and plan version.
The app would be available only on the local machine.
The proposed setup has no login system or user roles.
This scope choice awaits the user's answer.

## Reviewer setting decision

User answer on 30 November 2026:

The dashboard user enters their name once under **Settings**.
The dashboard uses that name for future approvals.
The local MVP has no login system.
Each approval stores the name used at that time with the approval time and plan version.
A changed name applies to future approvals and does not rewrite past records.

## Resolution comment

The user selected the approval flow, whole-plan scope, expiry, recovery rerun, lost-response behavior, manual code handling, and local reviewer setting.
The current decisions are recorded in the dated sections above.
They supersede the earlier pending proposals in this ticket.

Execution uses the exact approved plan and identified task set.
Every remedial write is covered by that approval and is recorded before submission.
Unexpected changes or unknown write results stop execution for review.
Validation precedes a task rerun.
An unlisted rollback requires another approved plan.
Recovery reports only the task state and output checks that were actually observed.

Exact database fields, polling intervals, and response field names are implementation details.
The proposed implementation defaults and completion checks are in [the implementation brief](../implementation-brief.md).
Budget limits, evidence-tool details, and evaluation criteria remain in their own tickets.
