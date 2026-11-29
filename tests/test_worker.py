import os
from datetime import datetime, timezone
from uuid import uuid4

import pytest

from app.models import ActionTarget, PipelineEvent, TaskSnapshot
from app.store import Store
from app.worker import Worker


@pytest.fixture
def worker():
    store = Store(os.getenv('TEST_DATABASE_URL', 'postgresql://airflow:airflow@localhost:5432/airflow'), schema='test_core_' + uuid4().hex)
    store.initialize()
    yield Worker(store)
    store.drop_schema()


def target(**changes):
    values = dict(airflow_instance='local', dag_id='crm_sync', run_id='run_1', task_id='extract', observed_try_number=2)
    values.update(changes)
    return ActionTarget(**values)


def event(event_id='evt_1', **changes):
    values = dict(event_id=event_id, pipeline_id='pl_crm_sync', pipeline_type='batch_etl', timestamp=datetime(2026, 11, 30, 1, tzinfo=timezone.utc), status='failed', target=target())
    values.update(changes)
    return PipelineEvent(**values)


def test_native_retry_event_is_durable_and_duplicate_does_not_queue(worker):
    failure = event()
    snapshot = TaskSnapshot(target=target(), state='up_for_retry', native_retry_pending=True)
    first = worker.intake_event(failure, snapshot)
    duplicate = worker.intake_event(failure, snapshot)
    restored = Worker(worker.store).get_incident(first['incident_id'])
    assert duplicate['incident_id'] == first['incident_id']
    assert restored['status'] == 'native_retry'
    assert restored['events'][0]['retry_count'] is None
    assert restored['events'][0]['attempt_history'] is None
    assert worker.claim_job('worker') is None


def plan_for(worker, incident_id, plan_id='plan_1', version=1, **changes):
    from app.models import PlanOperation, RecoveryPlan
    values = dict(plan_id=plan_id, incident_id=incident_id, version=version, target=target(), executable=True, reasoning='The source recovered.', recovery_basis='upstream_recovered', operations=[PlanOperation(operation_id='rerun', kind='rerun_task', target=target(), expected_state='failed')])
    values.update(changes)
    return RecoveryPlan(**values)


def exhausted(worker):
    return worker.intake_event(event(), TaskSnapshot(target=target(), state='failed', native_retry_pending=False))


def test_saved_plan_and_repeated_approval_keep_exact_version_and_reviewer(worker):
    incident = exhausted(worker)
    worker.claim_job('investigator')
    plan = plan_for(worker, incident['incident_id'])
    worker.create_plan(plan)
    saved = worker.save_plan(plan.plan_id, plan.version)
    assert saved['status'] == 'saved'
    assert worker.claim_job('executor') is None
    approval = worker.approve_plan(plan.plan_id, plan.version, 'Alex')
    repeated = Worker(worker.store).approve_plan(plan.plan_id, plan.version, 'New name')
    assert repeated['approval'] == approval['approval']
    assert repeated['approval']['reviewer_name'] == 'Alex'
    assert repeated['plan']['operations'][0]['target']['run_id'] == 'run_1'
    job = worker.claim_job('executor')
    assert job['document'] == {'plan_id': 'plan_1', 'version': 1}
    assert worker.claim_job('other') is None
