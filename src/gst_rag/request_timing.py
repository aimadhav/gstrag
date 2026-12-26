"""Structured timing events. Never record bodies, URLs with parameters or credentials."""
from contextlib import contextmanager
from contextvars import ContextVar
import json
import logging
import time
from uuid import uuid4

log = logging.getLogger("gst_rag.request_timing")
_id = ContextVar("gst_timing_id", default=None)
_parent = ContextVar("gst_timing_parent", default=None)
_accounting = ContextVar('gst_timing_accounting', default=None)


def configure_timing():
    """Emit one JSON line per span to stderr, independently of Langfuse."""
    if not log.handlers:
        handler = logging.StreamHandler()
        handler.setFormatter(logging.Formatter('%(message)s'))
        log.addHandler(handler)
    log.setLevel(logging.INFO)
    log.propagate = False


@contextmanager
def correlation(identifier=None):
    token = _id.set(identifier or str(uuid4()))
    parent = _parent.set(None)
    try:
        yield _id.get()
    finally:
        _parent.reset(parent)
        _id.reset(token)


@contextmanager
def timed(name):
    span = str(uuid4())
    parent = _parent.get()
    token = _parent.set(span)
    start = time.perf_counter()
    wall_start = time.time()
    outer = _accounting.get()
    account = {'children': 0.0}
    accounting_token = _accounting.set(account)
    outcome = {}
    log.info(json.dumps({'event': name + '.start', 'trace_id': _id.get(), 'span_id': span,
                         'parent_span_id': parent, 'start_timestamp': wall_start}))
    def result(status=None):
        if isinstance(status, int):
            outcome['http_status'] = status
    try:
        yield result
    except Exception as exc:
        outcome['error_type'] = type(exc).__name__
        raise
    finally:
        elapsed = round((time.perf_counter() - start) * 1000, 2)
        if outer is not None:
            outer['children'] += elapsed
        _accounting.reset(accounting_token)
        _parent.reset(token)
        log.info(json.dumps({'event': name + '.end', 'trace_id': _id.get(), 'span_id': span,
                             'parent_span_id': parent, 'duration_ms': elapsed,
                             'end_timestamp': time.time(),
                             'exclusive_duration_ms': round(max(0, elapsed - account['children']), 2), **outcome}))


def timed_http(name, send, *args, **kwargs):
    with timed(name) as status:
        response = send(*args, **kwargs)
        status(response.status_code)
        return response
