"""Who is acting right now: the logged-in user during a request, a label such as «import» when set, otherwise «system»."""
from contextlib import contextmanager
from contextvars import ContextVar

SYSTEM = "system"
IMPORT = "import"

_current = ContextVar("audit_actor", default=SYSTEM)


@contextmanager
def acting_as(actor):
    """Attribute log entries written inside the block to a user or to a label like IMPORT."""
    token = _current.set(actor)
    try:
        yield
    finally:
        _current.reset(token)


def current_actor():
    """Return (user, label) for the next log entry; exactly one of them is set."""
    actor = _current.get()
    if isinstance(actor, str):
        return None, actor
    if actor.is_authenticated:
        return actor, ""
    return None, SYSTEM


def actor_middleware(get_response):
    """Hold the request's user as actor for the whole request."""
    def middleware(request):
        with acting_as(request.user):
            return get_response(request)

    return middleware
