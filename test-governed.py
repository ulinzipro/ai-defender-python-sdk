from ulinzipro_ai import Client, governed, PermissionDenied

client = Client(
    api_key="1|yCf2NRDfVUY7348mFYUej9rZFveHPIxp5dUgs8Hda0a89393",
    base_url="http://127.0.0.1:8000/api/ai",
)


@governed(client, agent_id=2, action="tool.invoke", target="web.search")
def search_web(query):
    print(f"  [executed] search_web({query!r})")
    return f"results for {query}"


@governed(client, agent_id=2, action="tool.invoke", target="code.execute")
def execute_code(code):
    print(f"  [executed] execute_code({code!r})")  # Should NEVER print
    return "executed"


print("Test 1: allowed action (web.search)")
result = search_web("python tutorial")
print(f"  Result: {result}\n")

print("Test 2: denied action (code.execute)")
try:
    execute_code("rm -rf /")
    print("  ERROR: should have been blocked!")
except PermissionDenied as e:
    print(f"  Blocked correctly: {e}\n")

print("Test 3: context manager (allowed)")
with client.governed(agent_id=2, action="tool.invoke", target="web.search"):
    print("  [executed] inside context manager\n")

print("Test 4: context manager (denied)")
try:
    with client.governed(agent_id=2, action="tool.invoke", target="code.execute"):
        print("  ERROR: should have been blocked!")
except PermissionDenied as e:
    print(f"  Blocked correctly: {e}\n")

print("All tests passed")