class UlinziproError(Exception):
    """Base exception for all Ulinzipro SDK errors."""

    def __init__(self, message: str, status_code: int | None = None, response: dict | None = None):
        super().__init__(message)
        self.status_code = status_code
        self.response = response or {}


class AuthenticationError(UlinziproError):
    """Raised on 401/403 — invalid or expired token."""


class NotFoundError(UlinziproError):
    """Raised on 404 — resource doesn't exist or isn't yours."""


class ValidationError(UlinziproError):
    """Raised on 422 — the API rejected the request payload."""


class RateLimitError(UlinziproError):
    """Raised on 429 — too many requests."""


# ─── Governance exceptions (Phase 4E) ───

class GovernanceError(UlinziproError):
    """Base class for governance errors."""

    def __init__(self, message: str, evaluation_id: str | None = None):
        super().__init__(message)
        self.evaluation_id = evaluation_id


class PermissionDenied(GovernanceError):
    """Raised when policy denies the requested action."""


class ApprovalRequired(GovernanceError):
    """Raised when the action requires human approval before it can proceed."""