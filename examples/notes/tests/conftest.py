from collections.abc import Iterator

import pytest
from fastapi.testclient import TestClient
from tasx.interface_models import TaskRunRead

from notes_provider.config import Settings
from notes_provider.provider import build_provider
from notes_provider.provider_app import build_provider_app

API_KEY = "test-key-0123456789"


@pytest.fixture
def settings(tmp_path) -> Settings:
    return Settings(
        _env_file=None,
        base_url="http://testserver",
        api_key=API_KEY,
        database_path=tmp_path / "notes.db",
    )


@pytest.fixture(params=["Provider", "ProviderApp"])
def client(request, settings, monkeypatch) -> Iterator[TestClient]:
    """Every test runs against both versions of the provider, which must behave alike."""
    # Search must work without an LLM key.
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)
    if request.param == "Provider":
        app = build_provider(settings).build_app()
    else:
        app = build_provider_app(settings).build_app(include_root_endpoint=True, include_registry_endpoints=True)
    # The with block runs the app's startup and shutdown, as serving it does.
    with TestClient(app) as test_client:
        yield test_client


@pytest.fixture
def runner(monkeypatch) -> list[tuple[str, object]]:
    """Stands in for Althea's runner, recording what background tasks send it."""
    received: list[tuple[str, object]] = []

    async def send_message_to_agent(self, message_content, wake=True):
        received.append(("message", message_content))

    async def return_(self, results=None, wake_agent=True, **kwargs):
        received.append(("result", results))
        return self

    async def fail(self, reason, wake_agent=True):
        received.append(("failure", reason))
        return self

    monkeypatch.setattr(TaskRunRead, "send_message_to_agent", send_message_to_agent)
    monkeypatch.setattr(TaskRunRead, "return_", return_)
    monkeypatch.setattr(TaskRunRead, "fail", fail)
    return received


def key_for(user_id: str | None) -> dict[str, str]:
    """The Authorization header Althea sends, with the key a user entered."""
    token = API_KEY if user_id is None else f"{API_KEY}~{user_id}"
    return {"Authorization": f"Bearer {token}"}


def task_run(arguments: dict) -> dict:
    """The body Althea's runner posts to a task endpoint."""
    return {
        "id": "trn_test",
        "agent_id": "agt_test",
        "agent_session_id": "ses_test",
        "task_address": "test",
        "arguments": arguments,
        "created_at": 0.0,
        "updated_at": 0.0,
        "status": "pending",
        "state": None,
        "task_messages": [],
    }
