import os
import json
from datetime import datetime, timezone
from uuid import uuid4

import httpx
import pytest

from app.agent_runtime import AgentRunner, ModelSettings
from app.models import PipelineEvent
from app.store import Store
from app.worker import Worker


@pytest.fixture
def worker():
    store = Store(os.getenv('TEST_DATABASE_URL', 'postgresql://airflow:airflow@localhost:5432/airflow'), 'test_agents_' + uuid4().hex)
    store.initialize()
    yield Worker(store)
    store.drop_schema()


def event(**changes):
    data = dict(event_id='agent-event', pipeline_id='pl_crm_sync', pipeline_type='batch_etl', timestamp=datetime.now(timezone.utc), status='failed')
    data.update(changes)
    return PipelineEvent(**data)


@pytest.mark.asyncio
async def test_unknown_pipeline_still_runs_model_and_escalates(worker):
    requests = []
    def provider(request):
        body = json.loads(request.content)
        requests.append(body)
        if len(requests) == 1:
            return completion(body, [('read_evidence', {'kind': 'catalog'})])
        evidence = json.loads(body['messages'][-1]['content'])
        return completion(body, [('record_assessment', {'action': 'retry', 'reasoning': 'The catalog entry is missing.', 'confidence': 'low', 'evidence_refs': [evidence['reference']], 'missing_evidence': [evidence['reference']]})])
    runner = AgentRunner(worker, transport=httpx.MockTransport(provider), settings=ModelSettings(api_key='sample-key'))
    decision = await runner.triage(event(pipeline_id='pl_unknown'), 'unknown-incident')
    assert decision.action == 'escalate'
    assert 'Unknown pipeline' in decision.reasoning
    assert len(requests) == 2
    assert len(worker.model_calls('unknown-incident', 'triage')) == 2


@pytest.mark.asyncio
async def test_native_tool_result_reaches_typed_final_and_each_request_is_reserved(worker):
    requests = []
    def provider(request):
        wire_body = b''.join(request.stream)
        assert wire_body == request.content
        body = json.loads(wire_body)
        requests.append(body)
        assert len(worker.model_calls('cycle', 'triage')) == len(requests)
        if len(requests) == 1:
            message = {'role': 'assistant', 'content': None, 'tool_calls': [{'id': 'read-1', 'type': 'function', 'function': {'name': 'read_evidence', 'arguments': '{"kind":"catalog"}'}, 'extra_content': {'google': {'thought_signature': 'provider-private-signature'}}}]}
        else:
            history = body['messages']
            assistant = next(item for item in history if item.get('tool_calls'))
            assert assistant['tool_calls'][0]['extra_content']['google']['thought_signature'] == 'provider-private-signature'
            evidence = json.loads(history[-1]['content'])
            assert evidence['data']['max_retries'] == 5
            message = {'role': 'assistant', 'content': None, 'tool_calls': [{'id': 'final-1', 'type': 'function', 'function': {'name': 'record_assessment', 'arguments': json.dumps({'action': 'retry', 'reasoning': 'The source timed out.', 'confidence': 'medium', 'evidence_refs': [evidence['reference']], 'missing_evidence': []})}}]}
        return httpx.Response(200, json={'id': 'completion', 'object': 'chat.completion', 'created': 1, 'model': body['model'], 'choices': [{'index': 0, 'message': message, 'finish_reason': 'tool_calls'}], 'usage': {'prompt_tokens': 113, 'completion_tokens': 12, 'total_tokens': 220}})
    runner = AgentRunner(worker, transport=httpx.MockTransport(provider), settings=ModelSettings(api_key='sample-key'))
    decision = await runner.triage(event(), 'cycle')
    assert decision.action == 'retry', decision.reasoning
    assert len(requests) == 2
    calls = worker.model_calls('cycle', 'triage')
    assert calls[0]['usage']['total_tokens'] == 220
    assert calls[0]['usage']['unexplained_tokens'] == 95
    assert 'provider-private-signature' not in json.dumps(calls)


@pytest.mark.asyncio
async def test_json_context_preserves_target_keys_and_removes_credentials_on_the_wire(worker, monkeypatch):
    from app.models import ActionTarget
    monkeypatch.setenv('LOCAL_DATABASE_PASSWORD', 'airflow')
    target = ActionTarget(airflow_instance='local', dag_id='crm_sync', run_id='selected-run', task_id='extract_from_salesforce', observed_try_number=2)
    requests = []

    def provider(request):
        wire_body = b''.join(request.stream)
        assert wire_body == request.content
        body = json.loads(wire_body)
        requests.append(body)
        if len(requests) == 1:
            return completion(body, [('read_evidence', {'kind': 'catalog'})], content='Credential echo: airflow sample-key')
        assistant = next(message for message in body['messages'] if message['role'] == 'assistant')
        assert assistant['content'] == 'Credential echo: [REDACTED] [REDACTED]'
        evidence = json.loads(body['messages'][-1]['content'])
        return completion(body, [('record_assessment', {'action': 'retry', 'reasoning': 'The source timed out.', 'confidence': 'medium', 'evidence_refs': [evidence['reference']], 'missing_evidence': []})])

    runner = AgentRunner(worker, transport=httpx.MockTransport(provider), settings=ModelSettings(api_key='sample-key'))
    metadata = {'airflow_instance': 'local', 'connection_password': 'airflow', 'note': 'airflow sample-key', 'thinking': 'private thought'}
    decision = await runner.triage(event(target=target, metadata=metadata), 'structured-context')
    for body in requests:
        context = json.loads(next(message['content'] for message in body['messages'] if message['role'] == 'user'))
        assert context['target']['airflow_instance'] == 'local'
        assert context['metadata']['airflow_instance'] == 'local'
        assert context['metadata']['connection_password'] == '[REDACTED]'
        assert context['metadata']['note'] == '[REDACTED] [REDACTED]'
        assert context['metadata']['thinking'] == '[REDACTED_PRIVATE]'
    assert decision.action == 'retry', decision.reasoning
    assert len(requests) == 2


@pytest.mark.asyncio
async def test_unavailable_provider_logs_status_and_keeps_unknown_usage(worker, caplog):
    requests = []
    def provider(request):
        requests.append(request)
        return httpx.Response(503, json={'error': {'message': 'High demand', 'type': 'UNAVAILABLE'}})
    for _ in range(5):
        runner = AgentRunner(Worker(worker.store), transport=httpx.MockTransport(provider), settings=ModelSettings(api_key='sample-key'))
        decision = await runner.triage(event(), 'unavailable')
        assert decision.action == 'escalate'
    assert len(requests) == 4
    assert worker.agent_usage('unavailable', 'triage')['model_requests'] == 4
    assert all(call['status'] == 'unknown' and call['usage']['http_status'] == 503 for call in worker.model_calls('unavailable'))
    assert 'HTTP 503' in caplog.text
    assert 'High demand' in caplog.text


def completion(body, calls=None, content=None, usage=None):
    message = {'role': 'assistant', 'content': content}
    if calls:
        message['tool_calls'] = [{'id': 'call-' + str(index), 'type': 'function', 'function': {'name': name, 'arguments': json.dumps(arguments)}} for index, (name, arguments) in enumerate(calls)]
    return httpx.Response(200, json={'id': 'completion', 'object': 'chat.completion', 'created': 1, 'model': body['model'], 'choices': [{'index': 0, 'message': message, 'finish_reason': 'tool_calls' if calls else 'stop'}], 'usage': usage or {'prompt_tokens': 100, 'completion_tokens': 20, 'total_tokens': 120}})


@pytest.mark.asyncio
async def test_log_reads_are_bounded_redacted_and_reference_the_selected_run(worker):
    from app.models import ActionTarget
    target = ActionTarget(airflow_instance='local', dag_id='crm_sync', run_id='selected-run', task_id='extract_from_salesforce', observed_try_number=2)
    class Backend:
        async def inspect(self, kind, received_target, *, as_of, options):
            assert kind == 'logs'
            assert received_target == target
            assert options['line_count'] == 3
            assert options['character_limit'] == 4000
            return {'source': 'sample-airflow', 'observed_at': as_of.isoformat(), 'available': True, 'data': {'segments': [{'task_id': target.task_id, 'try_number': 1, 'lines': ['sample-key ' + ('X' * 12000)], 'cursor': 0, 'next_cursor': None, 'truncated': False}]}}
    requests = []
    def provider(request):
        body = json.loads(request.content)
        requests.append(body)
        if len(requests) == 1:
            return completion(body, [('read_evidence', {'kind': 'logs', 'line_count': 3, 'task_ids': [target.task_id], 'try_numbers': [1, 2], 'cursor': 0})])
        result = json.loads(body['messages'][-1]['content'])
        assert result['available'] is False
        assert result['truncated'] is True
        assert len(json.dumps(result)) < 6000
        assert 'sample-key' not in json.dumps(body['messages'])
        assert result['next_cursor'] is None
        return completion(body, [('record_assessment', {'action': 'escalate', 'reasoning': 'The bounded log needs more evidence.', 'confidence': 'low', 'evidence_refs': [result['reference']], 'missing_evidence': ['complete log']})])
    runner = AgentRunner(worker, Backend(), transport=httpx.MockTransport(provider), settings=ModelSettings(api_key='sample-key'))
    decision = await runner.triage(event(target=target), 'logs')
    assert decision.reasoning == 'The bounded log needs more evidence.', decision.reasoning


@pytest.mark.asyncio
async def test_local_evidence_separates_prior_runs_same_run_attempts_and_undeployed_source(worker):
    requests = []
    def provider(request):
        body = json.loads(request.content)
        requests.append(body)
        if len(requests) <= 3:
            kind = ('history', 'attempts', 'source')[len(requests) - 1]
            return completion(body, [('read_evidence', {'kind': kind})])
        results = [json.loads(message['content']) for message in body['messages'] if message['role'] == 'tool']
        history, attempts, source = results
        assert len(history['data']) == 1
        assert history['data'][0]['run_id'] == 'run_crm_20260715'
        assert attempts['data'] is None
        assert attempts['available'] is False
        assert source['deployed_verified'] is False
        assert 'crm_sync.py' in source['source']
        return completion(body, [('record_assessment', {'action': 'escalate', 'reasoning': 'Same-run attempts and the deployed source version remain unknown.', 'confidence': 'low', 'evidence_refs': [result['reference'] for result in results], 'missing_evidence': ['same-run attempts', 'deployed source version']})])
    runner = AgentRunner(worker, transport=httpx.MockTransport(provider), settings=ModelSettings(api_key='sample-key'))
    decision = await runner.triage(event(timestamp=datetime(2026, 7, 16, tzinfo=timezone.utc)), 'local')
    assert decision.reasoning == 'Same-run attempts and the deployed source version remain unknown.', decision.reasoning


@pytest.mark.asyncio
async def test_resolution_uses_read_only_backend_and_python_plan_authority(worker):
    from app.models import ActionTarget, RecoveryPlan, ResolveRequest
    target = ActionTarget(airflow_instance='local', dag_id='web_analytics', run_id='selected-run', task_id='aggregate_metrics', observed_try_number=3)
    observed = []
    class Backend:
        def resolve_target(self, request):
            return target
        async def inspect(self, kind, received_target, *, as_of, options):
            assert received_target == target
            observed.append(kind)
            data = {'configuration': {'key': 'web_analytics_user_column', 'exists': True, 'value': 'legacy_user_id'}, 'schema': {'table': 'public.web_events', 'columns': [{'column_name': 'user_id', 'data_type': 'text'}]}, 'task_state': {'state': 'failed'}}[kind]
            return {'source': 'sample-live-backend', 'observed_at': as_of.isoformat(), 'available': True, 'data': data}
        def prepare_plan(self, request, incident_id, assessment):
            assert observed == ['configuration', 'schema', 'task_state']
            assert assessment.action == 'retry'
            return RecoveryPlan(plan_id='python-authority', incident_id=incident_id, target=target, reasoning='This sample backend does not execute writes.')
    requests = []
    def provider(request):
        body = json.loads(request.content)
        requests.append(body)
        names = [tool['function']['name'] for tool in body['tools']]
        assert 'ask_resolution_question' not in names
        assert all('execute' not in name and 'rerun' not in name for name in names)
        if len(requests) <= 3:
            kind = ('configuration', 'schema', 'task_state')[len(requests) - 1]
            return completion(body, [('read_evidence', {'kind': kind})])
        results = [json.loads(message['content']) for message in body['messages'] if message['role'] == 'tool']
        return completion(body, [('record_assessment', {'action': 'retry', 'reasoning': 'The live setting differs from the schema.', 'confidence': 'high', 'evidence_refs': [result['reference'] for result in results], 'missing_evidence': []})])
    runner = AgentRunner(worker, Backend(), transport=httpx.MockTransport(provider), settings=ModelSettings(api_key='sample-key'))
    plan = await runner.resolve(ResolveRequest(dag_id=target.dag_id, task_id=target.task_id), 'resolution')
    assert plan.plan_id == 'python-authority'
    assert plan.executable is False


@pytest.mark.asyncio
@pytest.mark.parametrize(('changes', 'action'), [
    ({'pipeline_type': 'stream_consumer'}, 'escalate'),
    ({'pipeline_id': 'pl_revenue_daily', 'error_code': 'CHECKSUM_FAILED'}, 'escalate'),
    ({'pipeline_id': 'pl_revenue_daily', 'timestamp': datetime(2026, 7, 22, 7, 5, tzinfo=timezone.utc)}, 'escalate'),
    ({'pipeline_id': 'pl_risk_scores', 'metadata': {'cannot_meet_market_gate': True}}, 'escalate'),
    ({'pipeline_id': 'pl_report_export', 'pipeline_type': 'report_export', 'timestamp': datetime(2026, 7, 22, 8, 5, tzinfo=timezone.utc), 'rows_processed': 0}, 'skip'),
    ({'pipeline_id': 'pl_market_feed', 'pipeline_type': 'api_ingest'}, 'skip'),
    ({'pipeline_id': 'pl_report_export', 'pipeline_type': 'report_export', 'timestamp': datetime(2026, 7, 22, 6, 5, tzinfo=timezone.utc), 'rows_processed': 0, 'metadata': {'all_source_data_arrived': True}}, 'escalate'),
])
async def test_catalog_policy_overrides_model_assessment(worker, changes, action):
    requests = []
    def provider(request):
        body = json.loads(request.content)
        requests.append(body)
        if len(requests) == 1:
            return completion(body, [('read_evidence', {'kind': 'catalog'})])
        evidence = json.loads(body['messages'][-1]['content'])
        return completion(body, [('record_assessment', {'action': 'retry', 'reasoning': 'The event needs policy review.', 'confidence': 'medium', 'evidence_refs': [evidence['reference']], 'missing_evidence': []})])
    runner = AgentRunner(worker, transport=httpx.MockTransport(provider), settings=ModelSettings(api_key='sample-key'))
    decision = await runner.triage(event(**changes), 'policy')
    assert decision.action == action
    assert len(requests) == 2
    assert len(worker.model_calls('policy', 'triage')) == 2


@pytest.mark.asyncio
async def test_plain_text_decision_is_rejected_without_keyword_fallback(worker):
    def provider(request):
        return completion(json.loads(request.content), content='Please skip this incident. {"action":"retry"}')
    runner = AgentRunner(worker, transport=httpx.MockTransport(provider), settings=ModelSettings(api_key='sample-key'))
    decision = await runner.triage(event(), 'plain-text')
    assert decision.action == 'escalate'
    assert decision.missing_evidence == ['validated agent assessment']
    assert len(worker.model_calls('plain-text')) == 1


@pytest.mark.asyncio
async def test_evidence_limit_stops_before_another_model_request(worker):
    requests = []
    def provider(request):
        body = json.loads(request.content)
        requests.append(body)
        return completion(body, [('read_evidence', {'kind': 'catalog'})])
    runner = AgentRunner(worker, transport=httpx.MockTransport(provider), settings=ModelSettings(api_key='sample-key', tool_limit=1))
    decision = await runner.triage(event(), 'tool-limit')
    assert decision.action == 'escalate'
    assert len(requests) == 2
    assert worker.agent_usage('tool-limit', 'triage')['tool_calls'] == 1
    assert len(decision.evidence_refs) == 1


def test_agent_time_and_concurrent_request_limits_survive_worker_recreation(worker):
    from concurrent.futures import ThreadPoolExecutor
    from datetime import timedelta
    from app.worker import BudgetExceeded
    started = datetime.now(timezone.utc)
    worker.reserve_agent_step('time-limit', 'triage', now=started)
    with pytest.raises(BudgetExceeded, match='time limit'):
        Worker(worker.store).reserve_agent_step('time-limit', 'triage', 'model', now=started + timedelta(seconds=120))
    def reserve(_):
        try:
            return Worker(worker.store).reserve_agent_step('concurrent', 'resolve', 'model')
        except BudgetExceeded:
            return None
    with ThreadPoolExecutor(max_workers=8) as pool:
        rows = list(pool.map(reserve, range(8)))
    assert sum(row is not None for row in rows) == 4
    assert worker.agent_usage('concurrent', 'resolve')['model_requests'] == 4


@pytest.mark.asyncio
@pytest.mark.parametrize('background', [False, True])
async def test_only_background_triage_can_delegate_a_specific_question(worker, background):
    from app.models import ActionTarget
    target = ActionTarget(airflow_instance='local', dag_id='crm_sync', run_id='run', task_id='extract_from_salesforce', observed_try_number=2)
    requests = []
    resolver_requests = []
    def resolver(request):
        resolver_requests.append(json.loads(request.content))
        assert str(request.url) == 'http://resolver:8001/resolve'
        assert resolver_requests[-1]['question'] == 'Does the permitted setting exist?'
        assert resolver_requests[-1]['target']['run_id'] == 'run'
        assert 'airflow_password' not in resolver_requests[-1]
        return httpx.Response(200, json={'action': 'escalate', 'reasoning': 'The setting is unavailable.', 'missing_evidence': ['live setting']})
    def provider(request):
        body = json.loads(request.content)
        requests.append(body)
        tool_names = [tool['function']['name'] for tool in body['tools']]
        assert ('ask_resolution_question' in tool_names) is background
        if len(requests) == 1:
            if background:
                return completion(body, [('ask_resolution_question', {'kind': 'configuration', 'question': 'Does the permitted setting exist?'})])
            return completion(body, [('read_evidence', {'kind': 'catalog'})])
        result = json.loads(body['messages'][-1]['content'])
        return completion(body, [('record_assessment', {'action': 'escalate', 'reasoning': 'Further evidence is required.', 'confidence': 'low', 'evidence_refs': [result['reference']], 'missing_evidence': ['live setting']})])
    runner = AgentRunner(worker, transport=httpx.MockTransport(provider), resolver_transport=httpx.MockTransport(resolver), settings=ModelSettings(api_key='sample-key', resolver_url='http://resolver:8001'))
    await runner.triage(event(target=target), 'delegation', background=background)
    assert len(resolver_requests) == (1 if background else 0)


@pytest.mark.asyncio
async def test_public_triage_cannot_read_private_configuration(worker):
    class Backend:
        async def inspect(self, *args, **kwargs):
            pytest.fail('Triage must not read private configuration')
    requests = []
    def provider(request):
        body = json.loads(request.content)
        requests.append(body)
        tool = next(tool for tool in body['tools'] if tool['function']['name'] == 'read_evidence')
        assert 'configuration' not in tool['function']['parameters']['properties']['kind']['enum']
        if len(requests) == 1:
            return completion(body, [('read_evidence', {'kind': 'configuration'})])
        assert 'resolution agent' in body['messages'][-1]['content']
        return completion(body, content='A resolution question is required.')
    runner = AgentRunner(worker, Backend(), transport=httpx.MockTransport(provider), settings=ModelSettings(api_key='sample-key'))
    decision = await runner.triage(event(), 'private-check')
    assert decision.action == 'escalate'


@pytest.mark.asyncio
async def test_model_span_covers_transport_failure_without_exporting_secrets(worker, span_exporter):
    import asyncio
    async def unavailable(request):
        await asyncio.sleep(0.02)
        raise httpx.ReadError('sample-key secret provider body', request=request)
    runner = AgentRunner(worker, transport=httpx.MockTransport(unavailable), settings=ModelSettings(api_key='sample-key'))
    decision = await runner.triage(event(error_message='sample-key', metadata={'password': 'hidden'}), 'span-failure')
    spans = span_exporter.get_finished_spans()
    model = next(span for span in spans if span.name == 'model.request')
    agent = next(span for span in spans if span.name == 'triage.investigation')
    assert model.parent.span_id == agent.context.span_id
    assert model.end_time - model.start_time >= 20_000_000
    assert 'sample-key' not in str([span.attributes for span in spans])
    assert 'secret provider body' not in decision.reasoning
    assert worker.model_calls('span-failure')[0]['status'] == 'unknown'


@pytest.mark.asyncio
async def test_batch_reads_fit_final_decision_budget_and_persist_bounded_evidence(worker):
    incident = worker.intake_event(event())
    incident_id = incident['incident_id']
    requests = []
    def provider(request):
        body = json.loads(request.content)
        requests.append(body)
        if len(requests) == 1:
            return completion(body, [('read_evidence_batch', {'kinds': ['catalog', 'history', 'attempts']})])
        result = json.loads(body['messages'][-1]['content'])
        assert len(result['results']) == 3
        refs = [item['reference'] for item in result['results']]
        return completion(body, [('record_assessment', {'action': 'escalate', 'reasoning': 'Attempt history is unknown.', 'confidence': 'low', 'evidence_refs': refs, 'missing_evidence': ['same-run attempts']})])
    runner = AgentRunner(worker, transport=httpx.MockTransport(provider), settings=ModelSettings(api_key='sample-key'))
    decision = await runner.triage(event(), incident_id)
    assert decision.reasoning == 'Attempt history is unknown.'
    assert len(requests) == 2
    activity = worker.get_incident(incident_id)['activity']
    evidence = [item['evidence'] for item in activity if item['kind'] == 'agent_evidence']
    assert len(evidence) == 3
    assert worker.agent_usage(incident_id, 'triage')['tool_calls'] == 3
