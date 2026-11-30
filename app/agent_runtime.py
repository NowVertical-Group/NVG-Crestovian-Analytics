import asyncio
import json
import os
from dataclasses import dataclass, field
from datetime import datetime, timezone
from decimal import Decimal, ROUND_UP
from typing import Literal
from uuid import uuid4

import httpx
from llama_index.llms.openai_like import OpenAILike
from pydantic import BaseModel, ConfigDict, Field

from app.history import history_evidence
from app.models import PipelineEvent, RecoveryPlan, ResolveRequest, TriageDecision
from app.observability import observation, record_output, sanitized, start_model_span
from app.policy import get_policy
from app.triage import catalog_entry, pipeline_for_dag
from app.worker import BudgetExceeded


GOOGLE_ENDPOINT = 'https://generativelanguage.googleapis.com/v1beta/openai'


class AgentAssessment(BaseModel):
    model_config = ConfigDict(extra='forbid', strict=True)
    action: Literal['retry', 'skip', 'escalate']
    reasoning: str = Field(min_length=1, max_length=4000)
    confidence: Literal['high', 'medium', 'low']
    cause: str | None = Field(default=None, max_length=1000)
    evidence_refs: list[str] = Field(min_length=1, max_length=32)
    missing_evidence: list[str] = Field(max_length=32)


@dataclass(frozen=True)
class ModelSettings:
    api_key: str = field(default='', repr=False)
    base_url: str = GOOGLE_ENDPOINT
    model: str = 'gemma-4-31b-it'
    max_output_tokens: int = 2048
    max_input_bytes: int = 24000
    model_limit: int = 4
    tool_limit: int = 8
    timeout: int = 120
    input_price: Decimal | None = None
    output_price: Decimal | None = None
    price_source: str | None = None
    resolver_url: str | None = None

    def __post_init__(self):
        if not 1 <= self.max_output_tokens <= 2048 or not 1 <= self.max_input_bytes <= 24000:
            raise ValueError('Model input and output limits exceed the approved bounds')
        if not 1 <= self.model_limit <= 4 or not 1 <= self.tool_limit <= 8 or not 1 <= self.timeout <= 120:
            raise ValueError('Investigation limits exceed the approved bounds')

    @classmethod
    def from_env(cls):
        input_price = os.getenv('LLM_INPUT_PRICE_PER_MILLION')
        output_price = os.getenv('LLM_OUTPUT_PRICE_PER_MILLION')
        return cls(
            api_key=os.getenv('LLM_API_KEY', ''),
            base_url=os.getenv('LLM_BASE_URL', cls.base_url),
            model=os.getenv('LLM_MODEL', cls.model),
            model_limit=int(os.getenv('MODEL_REQUEST_LIMIT', '4')),
            tool_limit=int(os.getenv('TOOL_CALL_LIMIT', '8')),
            timeout=int(os.getenv('INVESTIGATION_TIMEOUT', '120')),
            input_price=Decimal(input_price) if input_price is not None else None,
            output_price=Decimal(output_price) if output_price is not None else None,
            price_source=os.getenv('LLM_PRICE_SOURCE'),
            resolver_url=os.getenv('RESOLUTION_SERVICE_URL'),
        )

    def prices(self):
        if self.base_url.rstrip('/') != GOOGLE_ENDPOINT:
            raise BudgetExceeded('This MVP permits only the configured Google provider endpoint')
        if self.model == 'gemma-4-31b-it':
            return Decimal('0'), Decimal('0'), 'https://aistudio.google.com/docs/pricing#gemma-4'
        if self.price_source and self.input_price is not None and self.output_price is not None:
            for amount in (self.input_price, self.output_price):
                if not amount.is_finite() or amount < 0:
                    raise BudgetExceeded('Model pricing is invalid')
            return self.input_price, self.output_price, self.price_source
        raise BudgetExceeded('Model pricing is missing for the configured provider and model')


class AgentSession:
    def __init__(self, runner, incident_id, agent, event):
        self.runner = runner
        self.worker = runner.worker
        self.settings = runner.settings
        self.incident_id = incident_id
        self.agent = agent
        self.event = event
        self.evidence = {}
        self.final = None
        self.signatures = {}
        self.pending_spans = {}
        self.limit_error = None
        self.secrets = (self.settings.api_key,)
        try:
            self.worker.get_incident(incident_id)
            self.has_incident = True
        except KeyError:
            self.has_incident = False

    def activity(self, kind, **details):
        if self.has_incident:
            document = self.clean({'kind': kind, 'agent': self.agent, **details})
            self.worker.record_activity(self.incident_id, document)

    def step(self, kind='start'):
        if self.limit_error:
            raise BudgetExceeded(self.limit_error)
        try:
            return self.worker.reserve_agent_step(self.incident_id, self.agent, kind, model_limit=self.settings.model_limit, tool_limit=self.settings.tool_limit, timeout=self.settings.timeout)
        except BudgetExceeded as error:
            self.limit_error = str(error)
            raise

    def clean(self, value):
        return sanitized(value, self.secrets)

    def clean_message(self, message):
        content = message.get('content')
        if not isinstance(content, str):
            return self.clean(message)
        try:
            document = json.loads(content)
        except ValueError:
            return self.clean(message)
        # Clean JSON values before encoding so credentials cannot change field names.
        cleaned = self.clean({key: value for key, value in message.items() if key != 'content'})
        cleaned['content'] = json.dumps(self.clean(document), ensure_ascii=False)
        return cleaned

    async def before_request(self, request):
        if self.settings.base_url.rstrip('/') != GOOGLE_ENDPOINT or str(request.url) != GOOGLE_ENDPOINT + '/chat/completions':
            raise ValueError('Unexpected provider request target')
        body = json.loads(request.content)
        if body.get('model') != self.settings.model or body.get('stream') is True:
            raise ValueError('Unexpected model or streaming request')
        output_limit = body.get('max_tokens', body.get('max_completion_tokens'))
        if not isinstance(output_limit, int) or not 0 < output_limit <= self.settings.max_output_tokens:
            raise ValueError('The provider output-token limit is missing or excessive')
        body['messages'] = [self.clean_message(message) for message in body['messages']]
        for message in body['messages']:
            for call in message.get('tool_calls', []):
                if call.get('id') in self.signatures:
                    call['extra_content'] = self.signatures[call['id']]
        encoded = json.dumps(body, ensure_ascii=False).encode()
        if len(encoded) > self.settings.max_input_bytes:
            raise BudgetExceeded('The bounded model context is exhausted')
        input_price, output_price, price_source = self.settings.prices()
        # UTF-8 bytes bound text tokens conservatively and include the tool schemas.
        maximum = (Decimal(self.settings.max_input_bytes) * input_price + Decimal(self.settings.max_output_tokens) * output_price) / Decimal(1000000)
        maximum = maximum.quantize(Decimal('0.00000001'), rounding=ROUND_UP)
        self.step('model')
        call_id = uuid4().hex
        reservation = self.worker.reserve_model_call(call_id, self.incident_id, self.agent, maximum)
        if not reservation['new_reservation']:
            raise BudgetExceeded('This provider request was already reserved')
        request.extensions['agent_call_id'] = call_id
        request.extensions['agent_price'] = (input_price, output_price, price_source)
        request._content = encoded
        request.stream = httpx.ByteStream(encoded)
        request.headers['content-length'] = str(len(encoded))
        self.pending_spans[call_id] = start_model_span(self.incident_id, self.agent, self.settings.model, body['messages'], self.secrets)
        self.activity('agent_model_started', call_id=call_id, model=self.settings.model)

    async def after_response(self, response):
        await response.aread()
        request = response.request
        call_id = request.extensions['agent_call_id']
        try:
            document = response.json()
        except ValueError:
            document = {}
        if not isinstance(document, dict):
            document = {}
        choices = document.get('choices')
        if not isinstance(choices, list):
            choices = []
        for choice in choices:
            if not isinstance(choice, dict):
                continue
            message = choice.get('message')
            if not isinstance(message, dict):
                continue
            calls = message.get('tool_calls')
            if not isinstance(calls, list):
                continue
            for call in calls:
                if not isinstance(call, dict):
                    continue
                tool_call_id = call.get('id')
                extra_content = call.get('extra_content')
                if isinstance(tool_call_id, str) and isinstance(extra_content, dict):
                    self.signatures[tool_call_id] = extra_content
        usage = document.get('usage')
        price_in, price_out, price_source = request.extensions['agent_price']
        record = {'http_status': response.status_code, 'model': self.settings.model, 'provider': self.settings.base_url, 'price_source': price_source}
        actual_cost = None
        if isinstance(usage, dict):
            for name, value in usage.items():
                if name not in record:
                    record[name] = value
            prompt = usage.get('prompt_tokens')
            output = usage.get('completion_tokens')
            total = usage.get('total_tokens')
            if all(type(value) is int and value >= 0 for value in (prompt, output, total)):
                record['unexplained_tokens'] = max(0, total - prompt - output)
                billable_output = max(output, total - prompt)
                record['conservative_output_tokens'] = billable_output
                actual_cost = (Decimal(prompt) * price_in + Decimal(billable_output) * price_out) / Decimal(1000000)
                actual_cost = actual_cost.quantize(Decimal('0.00000001'), rounding=ROUND_UP)
        self.worker.settle_model_call(call_id, actual_cost, self.clean(record))
        self.activity('agent_model_completed', call_id=call_id, usage=record)
        span = self.pending_spans.pop(call_id)
        try:
            record_output(span, {'http_status': response.status_code, 'usage': record, 'choices': self.clean(choices)}, self.secrets)
        finally:
            span.end()

    def close_pending(self):
        for call_id, span in self.pending_spans.items():
            self.worker.settle_model_call(call_id, usage={'status': 'no_response', 'usage_known': False})
            record_output(span, {'status': 'no_response', 'usage_known': False})
            span.end()
        self.pending_spans.clear()

    def finish(self, **values):
        self.step()
        assessment = AgentAssessment.model_validate(values)
        if any(reference not in self.evidence for reference in assessment.evidence_refs):
            raise ValueError('The assessment refers to evidence that was not read')
        unavailable = [reference for reference in assessment.evidence_refs if self.evidence[reference].get('available') is False]
        if unavailable and not assessment.missing_evidence:
            assessment = assessment.model_copy(update={'action': 'escalate', 'confidence': 'low', 'missing_evidence': unavailable})
        if assessment.missing_evidence and assessment.action != 'escalate':
            assessment = assessment.model_copy(update={'action': 'escalate', 'confidence': 'low'})
        self.final = self.clean(assessment.model_dump())
        self.activity('agent_assessment', assessment=self.final)
        return AgentAssessment.model_validate(self.final)


class AgentRunner:
    def __init__(self, worker, backend=None, *, transport=None, resolver_transport=None, settings=None):
        self.worker = worker
        self.backend = backend
        self.transport = transport
        self.resolver_transport = resolver_transport
        self.settings = settings or ModelSettings.from_env()

    async def triage(self, event, incident_id, background=False):
        event = PipelineEvent.model_validate(event)
        base = dict(event_id=event.event_id, incident_id=incident_id, target=event.target)
        if catalog_entry(event.pipeline_id) is None:
            return TriageDecision(**base, action='escalate', reasoning='Unknown pipeline', missing_evidence=['catalog policy'])
        policy = get_policy(event.pipeline_type)
        if policy is None:
            return TriageDecision(**base, action='escalate', reasoning='Unknown pipeline type')
        reason = policy.urgent_reason(event)
        if reason:
            return TriageDecision(**base, action='escalate', reasoning=reason)
        history = await history_evidence(event, self.backend)
        rule = policy.assessment_rule(event, catalog_entry(event.pipeline_id), history['data'], live=event.target is not None)
        live_web = event.target is not None and event.pipeline_id == 'pl_web_analytics'
        if rule and not live_web:
            return TriageDecision(**base, action=rule[0], reasoning=rule[1], confidence='high', evidence_refs=['catalog:' + event.pipeline_id])
        assessment = await self._run(event, incident_id, 'triage', background)
        if live_web:
            self.worker.record_activity(incident_id, {'kind': 'policy_history', 'evidence': history})
            if rule:
                assessment = assessment.model_copy(update={'action': rule[0], 'reasoning': assessment.reasoning + ' ' + rule[1]})
        return TriageDecision(**base, **assessment.model_dump())

    async def _run(self, event, incident_id, agent, background=False):
        from agents.tools import EvidenceTools
        from agents.triage_agent import build_triage_agent
        from agents.resolve_agent import build_resolve_agent

        session = AgentSession(self, incident_id, agent, event)
        try:
            self.settings.prices()
            limits = session.step()
            remaining = self.settings.timeout - (datetime.now(timezone.utc) - limits['started_at']).total_seconds()
            async with httpx.AsyncClient(transport=self.transport, event_hooks={'request': [session.before_request], 'response': [session.after_response]}, timeout=min(45, remaining), follow_redirects=False) as client:
                llm = OpenAILike(model=self.settings.model, api_base=self.settings.base_url, api_key=self.settings.api_key, is_chat_model=True, is_function_calling_model=True, context_window=self.settings.max_input_bytes + self.settings.max_output_tokens, max_tokens=self.settings.max_output_tokens, max_retries=0, timeout=min(45, remaining), temperature=0, async_http_client=client)
                tools = EvidenceTools(session).build(background=background)
                build = build_triage_agent if agent == 'triage' else build_resolve_agent
                function_agent = build(llm, tools, remaining)
                inputs = session.clean(event.model_dump(mode='json'))
                with observation(agent + '.investigation', 'AGENT', incident_id, agent, inputs, session.secrets) as span:
                    output = await asyncio.wait_for(function_agent.run(user_msg=json.dumps(inputs)), timeout=remaining)
                    if session.final is None:
                        raise ValueError('The model did not call the typed final assessment tool')
                    assessment = AgentAssessment.model_validate(output.raw)
                    record_output(span, assessment.model_dump(), session.secrets)
                    return assessment
        except Exception as error:
            reason = str(error) if isinstance(error, BudgetExceeded) else type(error).__name__
            references = list(session.evidence)
            return AgentAssessment(action='escalate', reasoning='Investigation stopped: ' + reason, confidence='low', evidence_refs=references or ['event:' + event.event_id], missing_evidence=['validated agent assessment'])
        finally:
            session.close_pending()

    async def resolve(self, request, incident_id):
        request = ResolveRequest.model_validate(request)
        if self.backend is None:
            raise ValueError('A live evidence backend is required to prepare a plan')
        target = await asyncio.to_thread(self.backend.resolve_target, request)
        request = request.model_copy(update={'target': target})
        pipeline_id = request.pipeline_id or pipeline_for_dag(request.dag_id)
        if pipeline_id is None:
            raise ValueError('Unknown pipeline')
        expected_pipeline = pipeline_for_dag(request.dag_id)
        if expected_pipeline != pipeline_id:
            raise ValueError('The pipeline ID does not match the DAG catalog')
        catalog = catalog_entry(pipeline_id)
        if 'pipeline_type' in request.model_fields_set and request.pipeline_type != catalog['type']:
            raise ValueError('The pipeline type does not match the DAG catalog')
        request = request.model_copy(update={'pipeline_type': catalog['type'], 'pipeline_id': pipeline_id})
        event = PipelineEvent(event_id='resolve:' + incident_id, pipeline_id=pipeline_id, pipeline_type=request.pipeline_type, timestamp=datetime.now(timezone.utc), status='failed', target=target, attempt_history=request.attempt_history, metadata={'question': request.question, 'triage': request.triage.model_dump(mode='json') if request.triage else None})
        policy = get_policy(event.pipeline_type)
        if policy is None:
            raise ValueError('Unknown pipeline type')
        assessment = await self._run(event, incident_id, 'resolve')
        plan = await asyncio.to_thread(self.backend.prepare_plan, request, incident_id, assessment)
        plan = RecoveryPlan.model_validate(plan)
        if plan.incident_id != incident_id or plan.target.task_key() != target.task_key():
            raise ValueError('The backend plan does not match the selected incident and target')
        if assessment.action != 'retry' or assessment.missing_evidence:
            missing = list(dict.fromkeys(plan.missing_evidence + assessment.missing_evidence))
            plan = plan.model_copy(update={'action': 'escalate', 'executable': False, 'reasoning': assessment.reasoning, 'missing_evidence': missing})
        error = policy.plan_error(plan) if plan.executable else None
        if error:
            plan = plan.model_copy(update={'action': 'escalate', 'executable': False, 'reasoning': error})
        return plan
