"""Optional Langfuse traces with opt-in chat input and public output."""
from contextlib import contextmanager
from contextvars import ContextVar
import math
import os
import re

from .privacy import sanitize_payload
from .request_timing import timed

_ACTIVE = ContextVar('gst_telemetry', default=None)
_SECRET_LIKE = re.compile(r'\b(?:sk-lf-|pk-lf-|AIza|sk-proj-|sk-ant-|tvly-|nvapi-)[\w-]+', re.I)
_METADATA = {'query_id', 'conversation_id', 'plan', 'privacy', 'status',
             'approval_kind', 'method', 'candidate_count', 'citation_count',
             'route', 'record_count', 'cache_hit', 'context_tokens', 'timings', 'model',
             'local_status', 'score', 'reason', 'http_status'}
_TIMINGS = {'queue_seconds', 'worker_seconds', 'initialisation_seconds',
            'retrieval_seconds', 'keyword_search_seconds', 'embedding_seconds',
            'vector_search_seconds', 'fusion_seconds', 'rerank_seconds',
            'generation_seconds', 'quality_seconds'}


def trace_metadata(values):
    def scalar(value):
        return (type(value) in (int, bool)
                or (type(value) is float and math.isfinite(value))
                or (isinstance(value, str) and len(value) <= 80))

    output = {key: value for key, value in values.items()
              if key in _METADATA and scalar(value)}
    timings = values.get('timings')
    if isinstance(timings, dict):
        output['timings'] = {key: value for key, value in timings.items()
                             if key in _TIMINGS and type(value) in (int, float)
                             and math.isfinite(value)}
    return sanitize_payload(output)


def mask_trace_io(value):
    if isinstance(value, str):
        return _SECRET_LIKE.sub('[SECRET_REDACTED]', sanitize_payload(value))
    if isinstance(value, dict):
        return {k: mask_trace_io(v) for k, v in value.items()}
    if isinstance(value, (list, tuple)):
        return [mask_trace_io(v) for v in value]
    return value


class Observation:
    def __init__(self, span=None, *, capture_chat_io=False, capture_stage_io=False):
        self.span = span
        self.capture_chat_io = capture_chat_io
        self.capture_stage_io = capture_stage_io and span is not None

    def update(self, **values):
        if self.span is None:
            return
        allowed = {'metadata', 'usage_details', 'model', 'level', 'status_message'}
        if self.capture_chat_io:
            allowed |= {'input', 'output'}
        values = {k: v for k, v in values.items() if k in allowed}
        try:
            if 'metadata' in values:
                values['metadata'] = trace_metadata(values['metadata'])
            for key in ('input', 'output'):
                if key in values:
                    values[key] = mask_trace_io(values[key])
            self.span.update(**sanitize_payload(values))
        except Exception:
            pass  # Observability must not change answer delivery.

    def detail(self, **values):
        """Only explicitly instrumented child I/O, independent of root chat I/O."""
        if not self.capture_stage_io:
            return
        try:
            self.span.update(**{k: mask_trace_io(v) for k, v in values.items()
                                if k in {'input', 'output'}})
        except Exception:
            pass


class Telemetry:
    def __init__(self, enabled=False, client=None, *, propagate=None, capture_chat_io=False,
                 capture_stage_io=False):
        self.status, self.client = 'disabled', None
        self.propagate = None
        self.capture_chat_io = capture_chat_io
        self.capture_stage_io = capture_stage_io
        if not enabled:
            return
        if client is not None:
            self.client, self.status = client, 'configured'
            self.propagate = propagate
            return
        if not all(os.environ.get(k) for k in ['LANGFUSE_PUBLIC_KEY', 'LANGFUSE_SECRET_KEY', 'LANGFUSE_BASE_URL']):
            self.status = 'not_configured'
            return
        try:
            from langfuse import Langfuse, propagate_attributes
            from langfuse.span_filter import is_langfuse_span
            from opentelemetry.sdk.trace import TracerProvider
            self.client = Langfuse(timeout=3, debug=False, tracer_provider=TracerProvider(),
                                   should_export_span=is_langfuse_span,
                                   mask=lambda **kwargs: sanitize_payload(kwargs.get('data')))
            self.propagate = propagate_attributes
            self.status = 'configured_not_live_verified'
        except Exception:
            self.status = 'unavailable'

    @contextmanager
    def observation(self, name, kind='span', model=None, metadata=None):
        context, span = None, None
        if self.client:
            try:
                context = self.client.start_as_current_observation(name=name, as_type=kind,
                    model=model, metadata=trace_metadata(metadata or {}))
                span = context.__enter__()
            except Exception:
                context = None
        try:
            observation = Observation(span, capture_chat_io=self.capture_chat_io and name == 'gst.question',
                                      capture_stage_io=self.capture_stage_io and name != 'gst.question')
            try:
                yield observation
            except Exception:
                observation.update(level='ERROR', status_message='stage_failed')
                raise
        finally:
            if context:
                try:
                    context.__exit__(None, None, None)  # Never send exception bodies to tracing.
                except Exception:
                    pass

    @contextmanager
    def trace(self, job):
        token = _ACTIVE.set(self)
        try:
            with self.observation('gst.question', metadata={
                'query_id': job['id'], 'conversation_id': job['conversation_id'],
                'plan': job['plan_at_retrieval'],
                'privacy': 'masked_chat_io' if self.capture_chat_io else 'metadata_only'}) as span:
                session = None
                if self.propagate and span.span is not None:
                    try:
                        session = self.propagate(session_id=job['conversation_id'],
                                                 tags=['gst-chat', job['plan_at_retrieval']])
                        session.__enter__()
                    except Exception:
                        session = None
                try:
                    if span.capture_chat_io:
                        span.update(input=job.get('question'))
                    yield span
                finally:
                    if session is not None:
                        try:
                            session.__exit__(None, None, None)
                        except Exception:
                            pass
        finally:
            _ACTIVE.reset(token)

    def close(self):
        if self.client:
            try:
                self.client.flush()
            except Exception:
                pass


@contextmanager
def stage(name, kind='span', model=None, metadata=None):
    telemetry = _ACTIVE.get()
    with timed(name):
        if telemetry is None:
            yield Observation()
        else:
            with telemetry.observation(name, kind, model, metadata) as span:
                yield span
