"""
Policy-enforced wrappers for Ulinzipro AI Defender.

The `governed` decorator and `GovernedContext` class enforce policy *before*
the wrapped function executes. If the policy denies the action, the function
never runs. If it allows, the function runs and its activity is auto-reported.
"""

import asyncio
import functools
import time
import uuid
from contextlib import contextmanager
from typing import TYPE_CHECKING, Any, Callable, Optional, TypeVar

from .exceptions import ApprovalRequired, PermissionDenied, UlinziproError

if TYPE_CHECKING:
    from .client import Client

F = TypeVar("F", bound=Callable[..., Any])


# ─── Public exceptions ───

class GovernanceError(UlinziproError):
    """Base class for governance-related errors."""


# ─── Core check function ───

def _check_policy(
    client: "Client",
    agent_id: int,
    action: str,
    target: Optional[str],
    context: Optional[dict],
    correlation_id: Optional[str],
) -> dict:
    """
    Evaluate policy and raise if not allowed.

    Returns the evaluation dict on allow (for use by the decorator).
    """
    evaluation = client.policies.evaluate(
        agent_id=agent_id,
        action=action,
        target=target,
        context={**(context or {}), "correlation_id": correlation_id},
    )

    decision = evaluation.decision
    if decision == "allow":
        return evaluation.__dict__
    if decision == "require_approval":
        raise ApprovalRequired(
            f"Action requires approval: {evaluation.reason}",
            evaluation_id=evaluation.evaluation_id,
        )
    # deny / rate_limited
    raise PermissionDenied(
        f"Action denied: {evaluation.reason}",
        evaluation_id=evaluation.evaluation_id,
    )


def _report_activity(
    client: "Client",
    agent_id: int,
    action: str,
    target: Optional[str],
    outcome: str,
    duration_ms: int,
    context: Optional[dict],
    correlation_id: str,
) -> None:
    """
    Report the completed activity. Never raises — failures are logged only.
    """
    try:
        client.events.report_activity(
            agent_id=agent_id,
            action=action,
            target=target,
            outcome=outcome,
            duration_ms=duration_ms,
            context={**(context or {}), "correlation_id": correlation_id},
        )
    except Exception:
        # Audit reporting must never break the customer's code
        pass


# ─── Decorator ───

def governed(
    client: "Client",
    agent_id: int,
    action: str,
    target: Optional[str] = None,
    context: Optional[dict] = None,
) -> Callable[[F], F]:
    """
    Decorator that enforces policy before calling the wrapped function.

    Usage:
        @governed(client, agent_id=42, action="tool.invoke", target="web.search")
        def search_web(query):
            return requests.get(...)

    If policy denies, PermissionDenied is raised before search_web runs.
    If allowed, search_web runs, and its execution is auto-reported.
    """

    def decorator(func: F) -> F:
        correlation_id = str(uuid.uuid4())

        # Detect async function
        if asyncio.iscoroutinefunction(func):
            @functools.wraps(func)
            async def async_wrapper(*args: Any, **kwargs: Any) -> Any:
                _check_policy(client, agent_id, action, target, context, correlation_id)
                start = time.perf_counter()
                try:
                    result = await func(*args, **kwargs)
                    duration = int((time.perf_counter() - start) * 1000)
                    _report_activity(
                        client, agent_id, action, target, "success",
                        duration, context, correlation_id,
                    )
                    return result
                except Exception:
                    duration = int((time.perf_counter() - start) * 1000)
                    _report_activity(
                        client, agent_id, action, target, "failure",
                        duration, context, correlation_id,
                    )
                    raise
            return async_wrapper  # type: ignore

        @functools.wraps(func)
        def sync_wrapper(*args: Any, **kwargs: Any) -> Any:
            _check_policy(client, agent_id, action, target, context, correlation_id)
            start = time.perf_counter()
            try:
                result = func(*args, **kwargs)
                duration = int((time.perf_counter() - start) * 1000)
                _report_activity(
                    client, agent_id, action, target, "success",
                    duration, context, correlation_id,
                )
                return result
            except Exception:
                duration = int((time.perf_counter() - start) * 1000)
                _report_activity(
                    client, agent_id, action, target, "failure",
                    duration, context, correlation_id,
                )
                raise
        return sync_wrapper  # type: ignore

    return decorator


# ─── Context manager ───

class GovernedContext:
    """
    Context manager variant for wrapping an arbitrary block of code.

    Usage:
        with client.governed(agent_id=42, action="db.write", target="users") as g:
            db.write(...)
            g.success()  # optional — success is inferred on clean exit

    On policy deny → PermissionDenied raised at __enter__.
    On exception in the block → activity reported as "failure" and exception re-raised.
    On clean exit → activity reported as "success".
    """

    def __init__(
        self,
        client: "Client",
        agent_id: int,
        action: str,
        target: Optional[str] = None,
        context: Optional[dict] = None,
    ):
        self._client = client
        self._agent_id = agent_id
        self._action = action
        self._target = target
        self._context = context
        self._correlation_id = str(uuid.uuid4())
        self._start: Optional[float] = None
        self._explicit_outcome: Optional[str] = None

    def __enter__(self) -> "GovernedContext":
        _check_policy(
            self._client, self._agent_id, self._action,
            self._target, self._context, self._correlation_id,
        )
        self._start = time.perf_counter()
        return self

    def __exit__(self, exc_type, exc_val, exc_tb) -> bool:
        duration = int((time.perf_counter() - self._start) * 1000) if self._start else 0
        outcome = self._explicit_outcome or ("failure" if exc_type else "success")
        _report_activity(
            self._client, self._agent_id, self._action,
            self._target, outcome, duration, self._context, self._correlation_id,
        )
        return False  # don't suppress exceptions

    def success(self) -> None:
        """Override the outcome to 'success' even if an exception occurred."""
        self._explicit_outcome = "success"

    def failure(self) -> None:
        """Override the outcome to 'failure' even on clean exit."""
        self._explicit_outcome = "failure"