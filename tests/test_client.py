import pytest
from ulinzipro_ai import Client, AuthenticationError


def test_client_requires_api_key():
    with pytest.raises(ValueError, match="api_key is required"):
        Client()


def test_client_reads_env_var(monkeypatch):
    monkeypatch.setenv("ULINZIPRO_AI_API_KEY", "aiagt_test_12345")
    client = Client()
    assert client.api_key == "aiagt_test_12345"


def test_client_rejects_bad_token():
    # Point at a closed port to trigger network error
    client = Client(api_key="invalid", base_url="http://127.0.0.1:1", max_retries=1)
    with pytest.raises(Exception):  # any network or auth error
        client.agents.list()