from typing import TYPE_CHECKING, Any, Optional

from ..models import Policy, PolicyDecision

if TYPE_CHECKING:
    from ..client import Client


class PoliciesResource:
    """Policy evaluation and permission management."""

    def __init__(self, client: "Client"):
        self._client = client

    def get(self, agent_id: int) -> dict[str, Any]:
        """Get the agent's policy and permissions."""
        return self._client.request("GET", f"/agents/{agent_id}/policy")

    def update(self, agent_id: int, **fields) -> Policy:
        """Update policy fields (default_action, quotas, business_hours)."""
        data = self._client.request("PUT", f"/agents/{agent_id}/policy", json=fields)
        return Policy(**data["policy"])

    def add_permission(
        self,
        agent_id: int,
        kind: str,
        target: str,
        decision: str,
        requires_approval: bool = False,
        note: Optional[str] = None,
    ) -> dict[str, Any]:
        """Add or update a permission rule. kind = tool | resource | rate_limit."""
        return self._client.request("POST", f"/agents/{agent_id}/permissions", json={
            "kind": kind,
            "target": target,
            "decision": decision,
            "requires_approval": requires_approval,
            "note": note,
        })

    def delete_permission(self, agent_id: int, permission_id: int) -> None:
        """Delete a permission rule."""
        self._client.request("DELETE", f"/agents/{agent_id}/permissions/{permission_id}")

    def evaluate(
        self,
        agent_id: int,
        action: str,
        target: Optional[str] = None,
        context: Optional[dict] = None,
    ) -> PolicyDecision:
        """Ask the policy engine: can this agent do this action on this target right now?"""
        data = self._client.request("POST", f"/agents/{agent_id}/evaluate", json={
            "action": action,
            "target": target,
            "context": context,
        })
        return PolicyDecision(**data["evaluation"])

    def list_evaluations(self, agent_id: int, decision: Optional[str] = None, page: int = 1) -> dict[str, Any]:
        """List past policy evaluations for this agent."""
        params = {"page": page}
        if decision:
            params["decision"] = decision
        return self._client.request("GET", f"/agents/{agent_id}/evaluations", params=params)