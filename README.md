# Ulinzipro AI Defender — Python SDK

Official Python SDK for [Ulinzipro AI Defender](https://ai.ulinzipro.com).
Register AI agents, report their activity, enforce governance policies, and stop rogue actions before they execute.

## Installation

```bash
pip install ulinzipro-ai
Quickstart
python
from ulinzipro_ai import Client

client = Client(api_key="aiagt_your_token_here")

# Register a new agent
response = client.agents.create(
    name="my-scraper",
    integration_type="sdk_python",
    description="Scrapes product data",
)
print(f"Agent ID: {response.agent.id}")
print(f"Secret (save this!): {response.credential.secret}")

# Check if the agent is allowed to do something
decision = client.policies.evaluate(
    agent_id=response.agent.id,
    action="tool.invoke",
    target="web.search",
)

if decision.decision != "allow":
    raise PermissionError(f"Blocked: {decision.reason}")

# Send a heartbeat (proves the agent is alive)
heartbeat = client.agents.heartbeat(response.agent.id)
print(f"Active today: {heartbeat.active_seconds_today} seconds")

# Report what the agent did
client.events.report_activity(
    agent_id=response.agent.id,
    action="tool.invoke",
    target="web.search",
    duration_ms=120,
)
Configuration
Env var	Default	Purpose
ULINZIPRO_AI_API_KEY	(required)	Your agent token, starts with aiagt_
ULINZIPRO_AI_BASE_URL	https://ai.ulinzipro.com/api/ai	API endpoint
The client also accepts api_key and base_url as constructor arguments, which override env vars.

Error handling
Every error includes the actual message from the API. If a request fails, you'll know why — not just that it failed.

python
from ulinzipro_ai import (
    AuthenticationError,
    RateLimitError,
    ValidationError,
    NotFoundError,
    UlinziproError,
)

try:
    client.agents.create(name="my-agent")
except AuthenticationError:
    print("Invalid API key")
except RateLimitError as e:
    print(f"Too many requests: {e}")
except ValidationError as e:
    print(f"Bad request: {e}")  # e.g. "Validation failed — Your Free plan allows 1 active agent(s)..."
except NotFoundError as e:
    print(f"Not found: {e}")
except UlinziproError as e:
    print(f"Unexpected error: {e}")
Enforcement (v1.1.0+)
The @governed decorator enforces policy before the function executes. If the policy denies the action, the function never runs.

This is the difference between monitoring and protection. The SDK blocks disallowed actions at the function boundary — even a compromised or careless agent cannot bypass it.

Decorator
python
from ulinzipro_ai import Client, governed, PermissionDenied

client = Client(api_key="aiagt_...")

@governed(client, agent_id=42, action="tool.invoke", target="web.search")
def search_web(query):
    return requests.get(f"https://api.search.example?q={query}")

try:
    search_web("test")
except PermissionDenied as e:
    print(f"Blocked: {e}")
What happens:

The SDK evaluates policy before search_web runs

If denied → PermissionDenied raised, the function body never executes

If allowed → the function runs, its duration is measured, and the activity is auto-reported

Async support
The decorator works on async def functions with no change to your code. If your agent is async (LangChain, FastAPI-based, MCP tools), @governed behaves identically.

python
@governed(client, agent_id=42, action="tool.invoke", target="web.search")
async def search_web_async(query):
    return await fetch(query)

# Customer calls with await
result = await search_web_async("test")
Context manager
Wrap a block of code (not just a single function) when the governed action spans multiple steps:

python
with client.governed(agent_id=42, action="db.write", target="users"):
    db.write_user(user_id)
    db.write_audit_log("user updated")
# Activity auto-reported when the block exits

# If policy denies, PermissionDenied is raised at the `with` statement,
# before ANY code inside the block runs.
Approval required
Some actions require human approval. If the policy returns require_approval, the SDK raises ApprovalRequired:

python
from ulinzipro_ai import ApprovalRequired

try:
    delete_all_users()
except ApprovalRequired as e:
    print(f"Waiting for approval: {e}")
    print(f"Evaluation ID: {e.evaluation_id}")
    # Notify your ops team with the evaluation ID, retry after approval
Automatic audit trail
Every decorated call reports:

Action and target (from the decorator)

Duration (auto-measured, in milliseconds)

Outcome (success or failure — failure is inferred if the function raises)

Correlation ID (shared across nested @governed calls)

The customer gets a complete audit trail without writing a single line of reporting code. Failures are reported too — if the wrapped function raises, the SDK reports outcome="failure" and re-raises the exception, so nothing is lost.

What this enables
python
@governed(client, agent_id=42, action="data.export", target="customers")
def export_customers():
    return db.customers.all()

# Even if the agent's code is compromised and tries to call export_customers()
# outside business hours, the policy will deny — PermissionDenied is raised,
# the function never runs, and the attempt is logged in the dashboard.
Your agents, under your control.

Async client (coming soon)
Full async client is on the roadmap for v1.2.0. The @governed decorator already supports async def functions today.

Links
- [Full documentation](https://ai.ulinzipro.com/docs/sdk/python)
- [Issue tracker](https://github.com/ulinzipro/ai-defender-sdks/issues)
- [Ulinzipro AI Defender](https://ai.ulinzipro.com)
<!-- mirror trigger -->
