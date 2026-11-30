import os
from dataclasses import dataclass
from decimal import Decimal


@dataclass(frozen=True)
class Settings:
    database_url: str = "postgresql://airflow:airflow@localhost:5432/airflow"
    database_schema: str = "pipeline_app"
    daily_budget: Decimal = Decimal("3.00")
    dashboard_poll_interval_ms: int = 2000
    model_request_limit: int = 4
    tool_call_limit: int = 8
    investigation_timeout: int = 120

    @classmethod
    def from_env(cls):
        settings = cls(
            database_url=os.getenv("DATABASE_URL", cls.database_url),
            database_schema=os.getenv("DATABASE_SCHEMA", cls.database_schema),
            daily_budget=Decimal(os.getenv("DAILY_MODEL_BUDGET_USD", "3.00")),
            dashboard_poll_interval_ms=int(os.getenv("DASHBOARD_POLL_INTERVAL_MS", "2000")),
            model_request_limit=int(os.getenv("MODEL_REQUEST_LIMIT", "4")),
            tool_call_limit=int(os.getenv("TOOL_CALL_LIMIT", "8")),
            investigation_timeout=int(os.getenv("INVESTIGATION_TIMEOUT", "120")),
        )
        if not settings.daily_budget.is_finite() or settings.daily_budget < 0:
            raise ValueError("DAILY_MODEL_BUDGET_USD must be a finite nonnegative amount")
        if not 2000 <= settings.dashboard_poll_interval_ms <= 3600000:
            raise ValueError("DASHBOARD_POLL_INTERVAL_MS must be between 2000 and 3600000")
        return settings
