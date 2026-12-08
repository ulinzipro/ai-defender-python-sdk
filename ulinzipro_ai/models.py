from datetime import datetime
from typing import Any, Optional
from pydantic import BaseModel, Field


class Agent(BaseModel):
    id: int
    name: str
    slug: str
    integration_type: str
    status: str
    risk_score: Optional[float] = None
    created_at: Optional[datetime] = None


class AgentCredential(BaseModel):
    id: int
    name: Optional[str] = None
    display_prefix: str
    scopes: list[str] = Field(default_factory=list)
    secret: Optional[str] = None  # Only returned on creation/rotation


class Policy(BaseModel):
    id: int
    ai_agent_id: int
    default_action: str
    hourly_request_quota: Optional[int] = None
    daily_request_quota: Optional[int] = None


class PolicyDecision(BaseModel):
    decision: str  # allow | deny | require_approval | rate_limited
    reason: str
    matched_rule_type: Optional[str] = None
    matched_permission_id: Optional[int] = None
    evaluation_id: str


class ActivityReport(BaseModel):
    event_id: str
    accepted: bool
    classification: Optional[str] = None
    risk_score: Optional[float] = None


class HeartbeatResult(BaseModel):
    recorded: bool
    active_seconds_today: int
    org_active_seconds_today: int


class CreateAgentResponse(BaseModel):
    agent: Agent
    credential: AgentCredential
    notice: str