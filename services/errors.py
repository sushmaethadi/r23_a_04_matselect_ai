"""Problems from external APIs, isolated per run, thread-safe, and safe from leaking secrets."""

from contextvars import ContextVar
import threading

ERRORS = []
_SCOPED_ERRORS = ContextVar("matselect_scoped_errors", default=None)
_LOCK = threading.Lock()


def start_error_scope():
    """Start an isolated error list for the current request/pipeline run."""
    bucket = []
    token = _SCOPED_ERRORS.set(bucket)
    return bucket, token


def end_error_scope(token):
    """Restore previous error scope."""
    _SCOPED_ERRORS.reset(token)


def current_errors():
    """Return the active run's errors or the global fallback list."""
    scoped = _SCOPED_ERRORS.get()
    return scoped if scoped is not None else ERRORS


def report(source, exc):
    """Record a sanitized external API failure without exposing URLs or secrets."""
    code = getattr(getattr(exc, "response", None), "status_code", None)
    if isinstance(exc, str):
        # Never echo arbitrary secret-bearing strings from exceptions
        detail = exc if len(exc) < 140 and "key=" not in exc.lower() and "sk-" not in exc.lower() else "ConfigurationError"
        if "missing" in exc.lower():
            detail = "API key missing"
        message = f"{source} request failed ({detail})."
    else:
        message = f"{source} request failed ({f'HTTP {code}' if code else type(exc).__name__})."

    target = current_errors()
    with _LOCK:
        if message not in target:
            target.append(message)
