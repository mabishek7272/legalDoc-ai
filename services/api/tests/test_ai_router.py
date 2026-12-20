import httpx
import pytest

from app.ai_router.openrouter import OpenRouterProvider
from app.ai_router.router import AIRouter, TASK_MODEL_MAP


class FakeTransport(httpx.BaseTransport):
    def __init__(self, response_json, status_code=200):
        self.response_json = response_json
        self.status_code = status_code
        self.requests = []

    def handle_request(self, request: httpx.Request) -> httpx.Response:
        self.requests.append(request)
        return httpx.Response(self.status_code, json=self.response_json)


def make_provider(transport):
    client = httpx.Client(transport=transport, base_url="https://openrouter.ai/api/v1")
    return OpenRouterProvider(api_key="sk-or-test", client=client)


def test_openrouter_provider_completion_success():
    transport = FakeTransport(
        {
            "choices": [{"message": {"content": "Hello from the model"}}],
            "usage": {"prompt_tokens": 10, "completion_tokens": 4, "total_tokens": 14},
        }
    )
    provider = make_provider(transport)

    result = provider.complete(model="anthropic/claude-sonnet-5", messages=[{"role": "user", "content": "hi"}])

    assert result.content == "Hello from the model"
    assert result.prompt_tokens == 10
    assert result.completion_tokens == 4
    assert result.total_tokens == 14

    sent_request = transport.requests[0]
    assert sent_request.headers["authorization"] == "Bearer sk-or-test"
    assert sent_request.url.path == "/api/v1/chat/completions"


def test_openrouter_provider_raises_on_http_error():
    transport = FakeTransport({"error": "bad request"}, status_code=400)
    provider = make_provider(transport)

    with pytest.raises(httpx.HTTPStatusError):
        provider.complete(model="anthropic/claude-sonnet-5", messages=[{"role": "user", "content": "hi"}])


def test_task_model_map_has_all_phase1_tasks():
    for task in ("extract", "classify", "compare", "draft", "research_synthesize", "compliance_check"):
        assert task in TASK_MODEL_MAP


def test_ai_router_logs_usage(db_session):
    transport = FakeTransport(
        {
            "choices": [{"message": {"content": "ok"}}],
            "usage": {"prompt_tokens": 1, "completion_tokens": 1, "total_tokens": 2},
        }
    )
    provider = make_provider(transport)
    router = AIRouter(provider=provider, db_session_factory=lambda: db_session)

    result = router.run_task(
        task_type="classify",
        messages=[{"role": "user", "content": "hi"}],
        user_id=None,
        matter_id=None,
    )

    assert result.content == "ok"

    from app.models import LLMUsageLog

    logs = db_session.query(LLMUsageLog).all()
    assert len(logs) == 1
    assert logs[0].task_type == "classify"
    assert logs[0].provider == "openrouter"
    assert logs[0].status == "success"
