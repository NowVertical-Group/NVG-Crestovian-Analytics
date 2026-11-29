from datetime import datetime, timedelta, timezone
from decimal import Decimal
from uuid import uuid4

from psycopg.types.json import Jsonb

from app.models import PipelineEvent, RecoveryPlan, TaskSnapshot
from app.policy import event_route, get_policy
from app.redaction import redact
from app.store import Store


class ConflictError(ValueError):
    pass


class BudgetExceeded(ValueError):
    pass


def utc_now():
    return datetime.now(timezone.utc)


def utc_time(value):
    value = value or utc_now()
    if value.tzinfo is None:
        raise ValueError('The time must include a timezone')
    return value.astimezone(timezone.utc)


class Worker:
    def __init__(self, store: Store):
        self.store = store

    def intake_event(self, event: PipelineEvent, snapshot: TaskSnapshot | None = None):
        event = PipelineEvent.model_validate(event)
        status, reason = event_route(event, snapshot)
        identity = event.target.task_key() if event.target else 'event:' + event.event_id
        document = redact(event.model_dump(mode='json'))
        with self.store.transaction() as connection:
            # The target lock also serializes distinct event IDs for the same task.
            connection.execute('SELECT pg_advisory_xact_lock(hashtextextended(%s, 0))', (identity,))
            previous = connection.execute('SELECT incident_id, document FROM events WHERE event_id=%s', (event.event_id,)).fetchone()
            if previous:
                if previous['document'] != document:
                    raise ConflictError('The event ID already identifies different evidence')
                return self._incident(connection, previous['incident_id'])
            incident_id = str(uuid4())
            incident_document = {'target': document.get('target'), 'reason': reason}
            row = connection.execute('''INSERT INTO incidents (incident_id, target_key, status, document)
                VALUES (%s,%s,%s,%s) ON CONFLICT (target_key) DO UPDATE
                SET status=EXCLUDED.status, document=EXCLUDED.document, updated_at=now()
                RETURNING incident_id''', (incident_id, identity, status, Jsonb(incident_document))).fetchone()
            incident_id = row['incident_id']
            connection.execute('INSERT INTO events VALUES (%s,%s,%s,now())', (event.event_id, incident_id, Jsonb(document)))
            self._activity(connection, incident_id, {'kind': 'event', 'event_id': event.event_id, 'status': status, 'reason': reason})
            if status == 'queued':
                self._queue(connection, 'investigate:' + incident_id, incident_id, 'investigate', {})
            return self._incident(connection, incident_id)

    def _activity(self, connection, incident_id, document):
        connection.execute('INSERT INTO activity (incident_id, document) VALUES (%s,%s)', (incident_id, Jsonb(redact(document))))

    def _queue(self, connection, job_id, incident_id, kind, document):
        connection.execute('INSERT INTO jobs (job_id,incident_id,kind,document) VALUES (%s,%s,%s,%s) ON CONFLICT DO NOTHING', (job_id, incident_id, kind, Jsonb(document)))

    def _incident(self, connection, incident_id):
        incident = connection.execute('SELECT * FROM incidents WHERE incident_id=%s', (incident_id,)).fetchone()
        if incident is None:
            raise KeyError(incident_id)
        result = dict(incident['document'])
        result.update(incident_id=incident_id, status=incident['status'])
        for table in ('events', 'activity', 'plans', 'operations'):
            order = 'captured_at' if table == 'events' else 'activity_id' if table == 'activity' else 'version' if table == 'plans' else 'created_at'
            rows = connection.execute(f'SELECT document FROM {table} WHERE incident_id=%s ORDER BY {order}', (incident_id,)).fetchall()
            result[table] = [row['document'] for row in rows]
        return result

    def get_incident(self, incident_id):
        with self.store.transaction() as connection:
            return self._incident(connection, incident_id)

    def list_incidents(self, limit=100):
        if not 1 <= limit <= 500:
            raise ValueError('The limit must be between 1 and 500')
        with self.store.transaction() as connection:
            rows = connection.execute('SELECT incident_id FROM incidents ORDER BY updated_at DESC LIMIT %s', (limit,)).fetchall()
            return [self._incident(connection, row['incident_id']) for row in rows]

    def record_activity(self, incident_id, document):
        with self.store.transaction() as connection:
            self._activity(connection, incident_id, document)

    def update_incident(self, incident_id, status, **details):
        with self.store.transaction() as connection:
            row = connection.execute('UPDATE incidents SET status=%s, document=document || %s, updated_at=now() WHERE incident_id=%s RETURNING incident_id', (status, Jsonb(redact(details)), incident_id)).fetchone()
            if row is None:
                raise KeyError(incident_id)
            self._activity(connection, incident_id, {'kind': 'status', 'status': status, **details})
            return self._incident(connection, incident_id)

    def claim_job(self, worker_id, lease_seconds=60, now=None):
        if not worker_id or lease_seconds < 1:
            raise ValueError('A worker ID and a positive lease are required')
        now = utc_time(now)
        with self.store.transaction() as connection:
            row = connection.execute('''SELECT job_id FROM jobs WHERE status='queued'
                OR (status='processing' AND lease_until<=%s)
                ORDER BY created_at FOR UPDATE SKIP LOCKED LIMIT 1''', (now,)).fetchone()
            if row is None:
                return None
            return connection.execute('''UPDATE jobs SET status='processing', worker_id=%s,
                lease_until=%s, delivery_attempts=delivery_attempts+1 WHERE job_id=%s RETURNING *''', (worker_id, now + timedelta(seconds=lease_seconds), row['job_id'])).fetchone()

    def finish_job(self, job_id, worker_id, delivery_attempts, status='completed'):
        if status not in {'completed', 'needs_review', 'failed'}:
            raise ValueError('Invalid job status')
        with self.store.transaction() as connection:
            row = connection.execute('''UPDATE jobs SET status=%s, lease_until=NULL
                WHERE job_id=%s AND worker_id=%s AND delivery_attempts=%s AND status='processing' RETURNING *''', (status, job_id, worker_id, delivery_attempts)).fetchone()
            if row is None:
                raise ConflictError('The job claim is no longer current')
            return row

    def create_plan(self, plan: RecoveryPlan):
        plan = RecoveryPlan.model_validate(plan)
        document = redact(plan.model_dump(mode='json'))
        with self.store.transaction() as connection:
            incident = connection.execute('SELECT target_key FROM incidents WHERE incident_id=%s FOR UPDATE', (plan.incident_id,)).fetchone()
            if incident is None:
                raise KeyError(plan.incident_id)
            if incident['target_key'] != plan.target.task_key():
                raise ConflictError('The plan does not identify the incident task')
            existing = connection.execute('SELECT document FROM plans WHERE plan_id=%s AND version=%s', (plan.plan_id, plan.version)).fetchone()
            if existing:
                if existing['document'] != document:
                    raise ConflictError('A stored plan version is immutable')
                return existing['document']
            latest = connection.execute('SELECT max(version) AS version FROM plans WHERE plan_id=%s', (plan.plan_id,)).fetchone()['version']
            if latest is not None and plan.version <= latest:
                raise ConflictError('The plan version must increase')
            connection.execute('INSERT INTO plans VALUES (%s,%s,%s,%s,%s)', (plan.plan_id, plan.version, plan.incident_id, plan.status, Jsonb(document)))
            self._activity(connection, plan.incident_id, {'kind': 'plan', 'plan_id': plan.plan_id, 'version': plan.version})
            return document

    def _plan(self, connection, plan_id, version, lock=False):
        suffix = ' FOR UPDATE' if lock else ''
        row = connection.execute('SELECT * FROM plans WHERE plan_id=%s AND version=%s' + suffix, (plan_id, version)).fetchone()
        if row is None:
            raise KeyError((plan_id, version))
        document = dict(row['document'])
        document['status'] = row['status']
        return document

    def get_plan(self, plan_id, version=None):
        with self.store.transaction() as connection:
            if version is None:
                version = connection.execute('SELECT max(version) AS version FROM plans WHERE plan_id=%s', (plan_id,)).fetchone()['version']
            plan = self._plan(connection, plan_id, version)
            row = connection.execute('SELECT document FROM approvals WHERE plan_id=%s AND version=%s', (plan_id, version)).fetchone()
            return {'plan': plan, 'approval': row['document'] if row else None}

    def save_plan(self, plan_id, version):
        with self.store.transaction() as connection:
            plan = self._plan(connection, plan_id, version, lock=True)
            if plan['status'] in {'pending_approval', 'saved'}:
                connection.execute("UPDATE plans SET status='saved' WHERE plan_id=%s AND version=%s", (plan_id, version))
                self._activity(connection, plan['incident_id'], {'kind': 'saved', 'plan_id': plan_id, 'version': version})
                plan['status'] = 'saved'
            return plan

    def approve_plan(self, plan_id, version, reviewer_name, now=None):
        reviewer_name = reviewer_name.strip()
        if not reviewer_name or len(reviewer_name) > 120:
            raise ValueError('Reviewer name must contain 1 to 120 characters')
        now = utc_time(now)
        with self.store.transaction() as connection:
            plan = self._plan(connection, plan_id, version, lock=True)
            existing = connection.execute('SELECT document FROM approvals WHERE plan_id=%s AND version=%s', (plan_id, version)).fetchone()
            if existing:
                return {'plan': plan, 'approval': existing['document']}
            latest = connection.execute('SELECT max(version) AS version FROM plans WHERE plan_id=%s', (plan_id,)).fetchone()['version']
            if latest != version:
                raise ConflictError('Only the latest stored version can be approved')
            parsed = RecoveryPlan.model_validate(plan)
            policy = get_policy(parsed.pipeline_type)
            error = policy.plan_error(parsed) if policy else 'Unknown pipeline type'
            if error:
                raise ConflictError(error)
            approval = {'plan_id': plan_id, 'version': version, 'reviewer_name': reviewer_name, 'approved_at': now.isoformat(), 'expires_at': (now + timedelta(minutes=30)).isoformat(), 'target': plan['target']}
            connection.execute('INSERT INTO approvals (plan_id,version,document,approved_at,expires_at) VALUES (%s,%s,%s,%s,%s)', (plan_id, version, Jsonb(approval), now, now + timedelta(minutes=30)))
            connection.execute("UPDATE plans SET status='approved' WHERE plan_id=%s AND version=%s", (plan_id, version))
            self._queue(connection, f'execute:{plan_id}:{version}', plan['incident_id'], 'execute', {'plan_id': plan_id, 'version': version})
            self._activity(connection, plan['incident_id'], {'kind': 'approval', **approval})
            plan['status'] = 'approved'
            return {'plan': plan, 'approval': approval}
