from .client import Client
from .exceptions import (
    UlinziproError,
    AuthenticationError,
    RateLimitError,
    NotFoundError,
    ValidationError,
    GovernanceError,
    PermissionDenied,
    ApprovalRequired,
)
from .governed import governed, GovernedContext
from .models import (
    Agent,
    AgentCredential,
    Policy,
    PolicyDecision,
    ActivityReport,
    HeartbeatResult,
)

__version__ = "1.1.0"  # bumped for 4E

__all__ = [
    "Client",
    "UlinziproError",
    "AuthenticationError",
    "RateLimitError",
    "NotFoundError",
    "ValidationError",
    "GovernanceError",
    "PermissionDenied",
    "ApprovalRequired",
    "governed",
    "GovernedContext",
    "Agent",
    "AgentCredential",
    "Policy",
    "PolicyDecision",
    "ActivityReport",
    "HeartbeatResult",
]