# Ulinzipro AI Defender â€” Python SDK

Official Python SDK for [Ulinzipro AI Defender](https://ai.ulinzipro.com).

Register AI agents, report their activity, enforce governance policies, and stop rogue actions before they execute.

## Installation

```bash
pip install ulinzipro-ai
```

## Quickstart

```python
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

# Send a heartbeat
heartbeat = client.agents.heartbeat(response.agent.id)
print(f"Active today: {heartbeat.active_seconds_today} seconds")

# Report what the agent did
client.events.report_activity(
    agent_id=response.agent.id,
    action="tool.invoke",
    target="web.search",
    duration_ms=120,
)
```

## Configuration

| Environment variable | Default | Purpose |
|---|---|---|
| `ULINZIPRO_AI_API_KEY` | Required | Your agent token, starts with `aiagt_` |
| `ULINZIPRO_AI_BASE_URL` | `https://ai.ulinzipro.com/api/ai` | API endpoint |

The client also accepts `api_key` and `base_url` as constructor arguments. These override environment variables.

## Error handling

Every error includes the actual message from the API.

```python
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
    print(f"Bad request: {e}")
except NotFoundError as e:
    print(f"Not found: {e}")
except UlinziproError as e:
    print(f"Unexpected error: {e}")
```

## Enforcement (v1.1.0+)

The `@governed` decorator enforces policy before the function executes. If the policy denies the action, the function never runs.

This is the difference between monitoring and protection. The SDK blocks disallowed actions at the function boundary.

### Decorator

```python
from ulinzipro_ai import Client, governed, PermissionDenied

client = Client(api_key="aiagt_...")

@governed(client, agent_id=42, action="tool.invoke", target="web.search")
def search_web(query):
    return requests.get(f"https://api.search.example?q={query}")

try:
    search_web("test")
except PermissionDenied as e:
    print(f"Blocked: {e}")
```

### What happens

- The SDK evaluates policy before `search_web` runs.
- If denied, `PermissionDenied` is raised and the function body never executes.
- If allowed, the function runs, its duration is measured, and the activity is automatically reported.

### Async support

The decorator also works on `async def` functions.

```python
@governed(client, agent_id=42, action="tool.invoke", target="web.search")
async def search_web_async(query):
    return await fetch(query)

# Call with await
result = await search_web_async("test")
```

### Context manager

Wrap a block of code when the governed action spans multiple steps.

```python
with client.governed(agent_id=42, action="db.write", target="users"):
    db.write_user(user_id)
    db.write_audit_log("user updated")

# Activity is automatically reported when the block exits.
```

If policy denies the action, `PermissionDenied` is raised at the `with` statement before the block executes.

### Approval required

Some actions require human approval. If the policy returns `require_approval`, the SDK raises `ApprovalRequired`.

```python
from ulinzipro_ai import ApprovalRequired

try:
    delete_all_users()
except ApprovalRequired as e:
    print(f"Waiting for approval: {e}")
    print(f"Evaluation ID: {e.evaluation_id}")
    # Notify your operations team and retry after approval.
```

### Automatic audit trail

Every decorated call reports:

- Action and target.
- Duration, measured in milliseconds.
- Outcome, including success or failure.
- Correlation ID shared across nested `@governed` calls.

If the wrapped function raises an exception, the SDK reports the failure and re-raises the exception.

### What this enables

```python
@governed(client, agent_id=42, action="data.export", target="customers")
def export_customers():
    return db.customers.all()
```

The policy can deny an export outside permitted conditions. When denied, the function does not run and the attempt is logged in the dashboard.

## Async client

A full async client is on the roadmap for v1.2.0. The `@governed` decorator already supports async functions.

## Links

- [Full documentation](https://ai.ulinzipro.com/docs/sdk/python)
- [Issue tracker](https://github.com/ulinzipro/ai-defender-python-sdk/issues)
- [Ulinzipro AI Defender](https://ai.ulinzipro.com)

<!-- mirror trigger -->
