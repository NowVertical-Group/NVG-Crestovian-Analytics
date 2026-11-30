"""Check sample evaluation behavior at the public HTTP boundary."""
import json

import httpx
import pytest
from fastapi.testclient import TestClient

from app.agent_runtime import AgentRunner, ModelSettings
from app.main import create_app
from tests.test_worker import worker


@pytest.mark.parametrize(('case_id', 'http_status', 'action'), [
    ('D07', 200, 'escalate'),
    ('D16', 200, 'escalate'),
    ('E05', 422, None),
])
def test_policy_samples_return_known_decisions_without_provider_or_operations(worker, case_id, http_status, action):
    from pathlib import Path
    cases = json.loads((Path(__file__).resolve().parents[1] / 'evals/cases.json').read_text())
    case = next(case for case in cases if case['id'] == case_id)
    requests = []
    def provider(request):
        requests.append(request)
        raise AssertionError('This policy case must not contact the provider')
    runner = AgentRunner(worker, transport=httpx.MockTransport(provider), settings=ModelSettings(api_key='unused'))
    with TestClient(create_app(worker=worker, runner=runner)) as client:
        response = client.post('/triage', json=case['input']['event'])
        assert response.status_code == http_status
        assert response.json().get('action') == action
        if action is not None:
            incident = client.get('/incidents/' + response.json()['incident_id']).json()
            assert incident['model_calls'] == []
            assert incident['operations'] == []
        assert requests == []
        assert worker.claim_job('test-evaluation') is None
