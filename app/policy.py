from app.models import PipelineEvent, RecoveryPlan, TaskSnapshot


class BatchETLPolicy:
    def urgent_reason(self, event: PipelineEvent) -> str | None:
        if "CHECKSUM" in (event.error_code or "").upper() or "CORRUPT" in (event.error_code or "").upper():
            return "Possible source corruption requires review"
        metadata = event.metadata or {}
        if event.pipeline_id == "pl_risk_scores" and metadata.get("cannot_meet_market_gate") is True:
            return "The upstream outage prevents completion before the market gate"
        if event.pipeline_id == "pl_revenue_daily" and metadata.get("sla_breached") is True:
            return "The revenue SLA breach requires immediate review"
        return None

    def operation_error(self, operation) -> str | None:
        if operation.target.map_index >= 0:
            return "Mapped tasks require manual handling with this Airflow API"
        if operation.kind == "manual":
            return "Manual operations cannot execute"
        if operation.kind == "rerun_task" and operation.expected_state not in {"failed", "upstream_failed"}:
            return "Only failed tasks can be rerun"
        if operation.kind == "set_variable":
            if operation.target.dag_id != "web_analytics" or operation.setting_key != "web_analytics_user_column" or operation.new_value != "user_id":
                return "The setting change is not permitted"
        return None

    def plan_error(self, plan: RecoveryPlan) -> str | None:
        if not plan.executable or not plan.operations:
            return "The plan has no executable operations"
        for operation in plan.operations:
            error = self.operation_error(operation)
            if error:
                return error
        if plan.missing_evidence:
            return "Required evidence is missing"
        if any(operation.kind == "rerun_task" for operation in plan.operations):
            if plan.recovery_basis is None:
                return "A rerun requires verified repair or confirmed upstream recovery"
        return None


class APIIngestPolicy(BatchETLPolicy):
    pass


class ReportExportPolicy(BatchETLPolicy):
    def urgent_reason(self, event: PipelineEvent) -> str | None:
        return super().urgent_reason(event)


_POLICIES = {"batch_etl": BatchETLPolicy(), "api_ingest": APIIngestPolicy(), "report_export": ReportExportPolicy()}


def get_policy(pipeline_type: str):
    return _POLICIES.get(pipeline_type)


def event_route(event: PipelineEvent, snapshot: TaskSnapshot | None) -> tuple[str, str | None]:
    policy = get_policy(event.pipeline_type)
    if policy is None:
        return "escalated", "Unknown pipeline type"
    urgent = policy.urgent_reason(event)
    if urgent:
        return "escalated", urgent
    if event.status != "failed":
        return "queued", None
    if event.target is None or snapshot is None:
        return "needs_review", "Current native retry state is unknown"
    if snapshot.target.task_key() != event.target.task_key():
        return "needs_review", "The task snapshot does not match the event target"
    if snapshot.state == "success" and snapshot.target.observed_try_number >= event.target.observed_try_number:
        return "resolved", None
    if snapshot.target.observed_try_number < event.target.observed_try_number:
        return "needs_review", "The live observation precedes the failed attempt"
    if snapshot.native_retry_pending is True or snapshot.state in {"up_for_retry", "running", "queued", "scheduled", "restarting"}:
        return "native_retry", None
    if snapshot.state == "success":
        return "resolved", None
    if snapshot.state == "failed" and snapshot.native_retry_pending is False:
        return "queued", None
    return "needs_review", "Native retry exhaustion is not established"
