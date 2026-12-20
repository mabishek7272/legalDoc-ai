import time
import uuid
from datetime import datetime, timezone
from typing import Callable

import httpx
from sqlalchemy.orm import Session

from app.ai_router.base import BaseLLMProvider, CompletionResult
from app.models import LLMUsageLog

# Task -> OpenRouter model string. Cheaper/faster models for extraction and
# classification; stronger reasoning models for drafting, comparison, and
# research synthesis. Benchmark-driven; adjust as Phase 2-5 add real usage.
TASK_MODEL_MAP: dict[str, str] = {
    "extract": "anthropic/claude-haiku-5.5",
    "classify": "anthropic/claude-haiku-5.5",
    "compare": "anthropic/claude-sonnet-5.5",
    "draft": "anthropic/claude-sonnet-5.5",
    "research_synthesize": "anthropic/claude-opus-5.5",
    "compliance_check": "anthropic/claude-sonnet-5.5",
}


class AIRouter:
    def __init__(
        self,
        provider: BaseLLMProvider,
        db_session_factory: Callable[[], Session],
        max_retries: int = 2,
    ):
        self.provider = provider
        self.db_session_factory = db_session_factory
        self.max_retries = max_retries

    def run_task(
        self,
        *,
        task_type: str,
        messages: list[dict],
        user_id: uuid.UUID | None,
        matter_id: uuid.UUID | None,
    ) -> CompletionResult:
        model = TASK_MODEL_MAP[task_type]
        db = self.db_session_factory()

        attempt = 0
        start = time.monotonic()
        while True:
            try:
                result = self.provider.complete(model=model, messages=messages)
                self._log_usage(db, task_type, model, result, user_id, matter_id, start, status="success")
                return result
            except httpx.HTTPStatusError as exc:
                attempt += 1
                if attempt > self.max_retries or exc.response.status_code < 500:
                    self._log_usage(db, task_type, model, None, user_id, matter_id, start, status="failed")
                    raise

    @staticmethod
    def _log_usage(
        db: Session,
        task_type: str,
        model: str,
        result: CompletionResult | None,
        user_id: uuid.UUID | None,
        matter_id: uuid.UUID | None,
        start: float,
        status: str,
    ) -> None:
        latency_ms = int((time.monotonic() - start) * 1000)
        log = LLMUsageLog(
            timestamp=datetime.now(timezone.utc),
            user_id=user_id,
            matter_id=matter_id,
            task_type=task_type,
            model=model,
            provider="openrouter",
            prompt_tokens=result.prompt_tokens if result else 0,
            completion_tokens=result.completion_tokens if result else 0,
            total_tokens=result.total_tokens if result else 0,
            latency_ms=latency_ms,
            status=status,
        )
        db.add(log)
        db.commit()
