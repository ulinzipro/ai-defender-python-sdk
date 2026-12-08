from typing import TYPE_CHECKING, Any, Optional

from ..models import Agent, AgentCredential, CreateAgentResponse

if TYPE_CHECKING:
    from ..client import Client


class AgentsResource:
    """Agent CRUD and lifecycle operations."""

    def __init__(self, client: "Client"):
        self._client = client

    def list(self, status: Optional[str] = None, search: Optional[str] = None, page: int = 1) -> dict[str, Any]:
        """List agents for the authenticated organization."""
        params = {"page": page}
        if status:
            params["status"] = status
        if search:
            params["search"] = search
        return self._client.request("GET", "/agents", params=params)

    def create(
        self,
        name: str,
        integration_type: str = "sdk_python",
        description: Optional[str] = None,
        external_agent_id: Optional[str] = None,
    ) -> CreateAgentResponse:
        """Create a new agent. Returns the agent and its first credential (secret shown once)."""
        data = self._client.request("POST", "/agents", json={
            "name": name,
            "integration_type": integration_type,
            "description": description,
            "external_agent_id": external_agent_id,
        })
        return CreateAgentResponse(
            agent=Agent(**data["agent"]),
            credential=AgentCredential(**data["credential"]),
            notice=data.get("notice", ""),
        )

    def get(self, agent_id: int) -> Agent:
        """Get an agent by ID."""
        data = self._client.request("GET", f"/agents/{agent_id}")
        return Agent(**data["agent"])

    def update(self, agent_id: int, **fields) -> Agent:
        """Update agent fields (name, description, external_agent_id)."""
        data = self._client.request("PUT", f"/agents/{agent_id}", json=fields)
        return Agent(**data["agent"])

    def delete(self, agent_id: int) -> None:
        """Delete an agent (soft delete)."""
        self._client.request("DELETE", f"/agents/{agent_id}")

    def suspend(self, agent_id: int, reason: Optional[str] = None) -> Agent:
        """Suspend an agent — no actions allowed until resumed."""
        data = self._client.request("POST", f"/agents/{agent_id}/suspend", json={"reason": reason})
        return Agent(**data["agent"])

    def resume(self, agent_id: int) -> Agent:
        """Resume a suspended agent."""
        data = self._client.request("POST", f"/agents/{agent_id}/resume")
        return Agent(**data["agent"])

    def rotate_credential(self, agent_id: int, name: Optional[str] = None) -> AgentCredential:
        """Rotate the agent's credential. Old credential revoked; new secret shown once."""
        data = self._client.request("POST", f"/agents/{agent_id}/rotate-credential", json={"name": name})
        return AgentCredential(**data["credential"])