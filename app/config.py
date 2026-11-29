import os
from dataclasses import dataclass
from decimal import Decimal


@dataclass(frozen=True)
class Settings:
    database_url: str = "postgresql://airflow:airflow@localhost:5432/airflow"
    database_schema: str = "pipeline_app"
    daily_budget: Decimal = Decimal("3.00")
    model_request_limit: int = 4
    tool_call_limit: int = 8
    investigation_timeout: int = 120

    @classmethod
    def from_env(cls):
        return cls(
            database_url=os.getenv("DATABASE_URL", cls.database_url),
            database_schema=os.getenv("DATABASE_SCHEMA", cls.database_schema),
            model_request_limit=int(os.getenv("MODEL_REQUEST_LIMIT", "4")),
            tool_call_limit=int(os.getenv("TOOL_CALL_LIMIT", "8")),
            investigation_timeout=int(os.getenv("INVESTIGATION_TIMEOUT", "120")),
        )
