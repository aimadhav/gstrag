"""Monotonic admission budget shared by sequential model attempts."""
from contextlib import contextmanager
from contextvars import ContextVar
import time

_deadline = ContextVar('model_deadline', default=None)


@contextmanager
def model_budget(seconds=30):
    token = _deadline.set(time.monotonic() + seconds)
    try:
        yield
    finally:
        _deadline.reset(token)


def request_timeout():
    deadline = _deadline.get()
    if deadline is None:
        return (5, 120)
    remaining = deadline - time.monotonic()
    if remaining <= .1:
        raise TimeoutError('Model budget exhausted')
    return (min(5, remaining / 2), max(.05, remaining / 2))
