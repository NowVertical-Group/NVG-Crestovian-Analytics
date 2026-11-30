from contextlib import contextmanager
import re

import psycopg
from psycopg.rows import dict_row
from psycopg import sql


class Store:
    def __init__(self, database_url: str, schema: str = 'pipeline_app'):
        if not re.fullmatch(r'[a-z][a-z0-9_]{0,62}', schema):
            raise ValueError('Invalid application schema name')
        self.database_url = database_url
        self.schema = schema

    @contextmanager
    def transaction(self):
        with psycopg.connect(self.database_url, row_factory=dict_row) as connection:
            connection.execute(sql.SQL('SET LOCAL search_path TO {}').format(sql.Identifier(self.schema)))
            yield connection

    def initialize(self):
        with psycopg.connect(self.database_url) as connection:
            connection.execute('SELECT pg_advisory_xact_lock(hashtext(%s))', (self.schema,))
            connection.execute(sql.SQL('CREATE SCHEMA IF NOT EXISTS {}').format(sql.Identifier(self.schema)))
            connection.execute(sql.SQL('SET LOCAL search_path TO {}').format(sql.Identifier(self.schema)))
            connection.execute('''
                CREATE TABLE IF NOT EXISTS incidents (
                    incident_id text PRIMARY KEY,
                    target_key text NOT NULL UNIQUE,
                    status text NOT NULL,
                    document jsonb NOT NULL,
                    updated_at timestamptz NOT NULL DEFAULT now()
                );
                CREATE TABLE IF NOT EXISTS events (
                    event_id text PRIMARY KEY,
                    incident_id text NOT NULL REFERENCES incidents,
                    document jsonb NOT NULL,
                    source_document jsonb NOT NULL,
                    captured_at timestamptz NOT NULL DEFAULT now()
                );
                CREATE TABLE IF NOT EXISTS activity (
                    activity_id bigserial PRIMARY KEY,
                    incident_id text NOT NULL REFERENCES incidents,
                    document jsonb NOT NULL,
                    created_at timestamptz NOT NULL DEFAULT now()
                );
                CREATE TABLE IF NOT EXISTS jobs (
                    job_id text PRIMARY KEY,
                    incident_id text NOT NULL REFERENCES incidents,
                    kind text NOT NULL,
                    document jsonb NOT NULL,
                    status text NOT NULL DEFAULT 'queued',
                    worker_id text,
                    lease_until timestamptz,
                    delivery_attempts integer NOT NULL DEFAULT 0,
                    created_at timestamptz NOT NULL DEFAULT now()
                );
                CREATE TABLE IF NOT EXISTS plans (
                    plan_id text NOT NULL,
                    version integer NOT NULL,
                    incident_id text NOT NULL REFERENCES incidents,
                    status text NOT NULL,
                    document jsonb NOT NULL,
                    PRIMARY KEY (plan_id, version)
                );
                CREATE TABLE IF NOT EXISTS approvals (
                    plan_id text NOT NULL,
                    version integer NOT NULL,
                    document jsonb NOT NULL,
                    approved_at timestamptz NOT NULL,
                    expires_at timestamptz NOT NULL,
                    used_at timestamptz,
                    PRIMARY KEY (plan_id, version),
                    FOREIGN KEY (plan_id, version) REFERENCES plans
                );
                CREATE TABLE IF NOT EXISTS operations (
                    operation_key text PRIMARY KEY,
                    plan_id text NOT NULL,
                    version integer NOT NULL,
                    incident_id text NOT NULL REFERENCES incidents,
                    resource_key text NOT NULL,
                    kind text NOT NULL,
                    status text NOT NULL,
                    document jsonb NOT NULL,
                    created_at timestamptz NOT NULL DEFAULT now(),
                    FOREIGN KEY (plan_id, version) REFERENCES plans
                );
                CREATE TABLE IF NOT EXISTS resource_locks (
                    resource_key text PRIMARY KEY,
                    operation_key text NOT NULL REFERENCES operations
                );
                CREATE TABLE IF NOT EXISTS budget_days (
                    day date PRIMARY KEY,
                    committed numeric(18, 8) NOT NULL DEFAULT 0
                );
                CREATE TABLE IF NOT EXISTS model_calls (
                    call_id text PRIMARY KEY,
                    day date NOT NULL REFERENCES budget_days,
                    requested_at timestamptz,
                    incident_id text NOT NULL,
                    agent text NOT NULL,
                    maximum_cost numeric(18, 8) NOT NULL,
                    actual_cost numeric(18, 8),
                    document jsonb NOT NULL
                );
                ALTER TABLE model_calls ADD COLUMN IF NOT EXISTS requested_at timestamptz;
                CREATE INDEX IF NOT EXISTS jobs_claim ON jobs (status, lease_until);
                CREATE TABLE IF NOT EXISTS agent_limits (
                    incident_id text NOT NULL,
                    agent text NOT NULL,
                    started_at timestamptz NOT NULL,
                    model_requests integer NOT NULL DEFAULT 0,
                    tool_calls integer NOT NULL DEFAULT 0,
                    PRIMARY KEY (incident_id, agent)
                );
                CREATE INDEX IF NOT EXISTS events_incident ON events (incident_id);
                CREATE INDEX IF NOT EXISTS operations_resource ON operations (resource_key, kind);
            ''')

    def drop_schema(self):
        if not self.schema.startswith('test_'):
            raise ValueError('Only test schemas can be dropped')
        with psycopg.connect(self.database_url) as connection:
            connection.execute(sql.SQL('DROP SCHEMA IF EXISTS {} CASCADE').format(sql.Identifier(self.schema)))
