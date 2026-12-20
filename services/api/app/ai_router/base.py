from abc import ABC, abstractmethod
from dataclasses import dataclass


@dataclass
class CompletionResult:
    content: str
    prompt_tokens: int
    completion_tokens: int
    total_tokens: int


class BaseLLMProvider(ABC):
    """Generic interface so a future provider (e.g. a local adapter) can be
    added without reworking callers, even though Phase 1 ships only one
    concrete implementation (OpenRouter)."""

    @abstractmethod
    def complete(self, *, model: str, messages: list[dict]) -> CompletionResult:
        raise NotImplementedError
