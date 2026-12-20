import httpx

from app.ai_router.base import BaseLLMProvider, CompletionResult


class OpenRouterProvider(BaseLLMProvider):
    def __init__(self, api_key: str, client: httpx.Client | None = None, timeout: float = 30.0):
        self._owns_client = client is None
        self.client = client or httpx.Client(base_url="https://openrouter.ai/api/v1", timeout=timeout)
        self.api_key = api_key

    def complete(self, *, model: str, messages: list[dict]) -> CompletionResult:
        response = self.client.post(
            "/chat/completions",
            headers={"Authorization": f"Bearer {self.api_key}"},
            json={"model": model, "messages": messages},
        )
        response.raise_for_status()
        body = response.json()

        usage = body.get("usage", {})
        return CompletionResult(
            content=body["choices"][0]["message"]["content"],
            prompt_tokens=usage.get("prompt_tokens", 0),
            completion_tokens=usage.get("completion_tokens", 0),
            total_tokens=usage.get("total_tokens", 0),
        )

    def close(self) -> None:
        if self._owns_client:
            self.client.close()
