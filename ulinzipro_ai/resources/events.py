from typing import TYPE_CHECKING, Any, Optional

from ..models import ActivityReport, HeartbeatResult

if TYPE_CHECKING:
    from ..client import Client


class EventsResource:
    """Event and activity reporting."""

    def __init__(self, client: "Client"):
        self._client = client

    def report_activity(
        self,
        agent_id: int,
        action: str,
        target: Optional[str] = None,
        outcome: str = "success",
        duration_ms: Optional[int] = None,
        context: Optional[dict] = None,
    ) -> ActivityReport:
        """Report an activity performed by the agent. Used for anomaly detection and quota accounting."""
        data = self._client.request("POST", f"/agents/{agent_id}/evaluate", json={
            "action": action,
            "target": target,
            "context": {**(context or {}), "outcome": outcome, "duration_ms": duration_ms},
        })
        return ActivityReport(
            event_id=data["evaluation"]["evaluation_id"],
            accepted=True,
            classification=None,
            risk_score=None,
        )

    def heartbeat(self, agent_id: int) -> HeartbeatResult:
        """Send a heartbeat. Proves the agent is alive and increments active seconds."""
        data = self._client.request("POST", f"/agents/{agent_id}/heartbeat")
        return HeartbeatResult(**data)

    def usage(self) -> dict[str, Any]:
        """Get usage summary for the organization."""
        return self._client.request("GET", "/usage")

    def usage_for_agent(self, agent_id: int) -> dict[str, Any]:
        """Get usage breakdown for a specific agent."""
        return self._client.request("GET", f"/usage/agents/{agent_id}")