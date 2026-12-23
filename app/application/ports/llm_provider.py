"""Provider-neutral request and response contracts for model tool calling."""

from dataclasses import dataclass
from typing import Literal, Protocol


@dataclass(frozen=True, slots=True)
class LLMToolDeclaration:
    name: str
    description: str
    parameters: dict[str, object]


@dataclass(frozen=True, slots=True)
class LLMToolCall:
    call_id: str
    name: str
    arguments: dict[str, object]


@dataclass(frozen=True, slots=True)
class LLMToolResult:
    call_id: str
    name: str
    result: dict[str, object]


@dataclass(frozen=True, slots=True)
class LLMRequest:
    system_instruction: str
    user_message: str
    tools: tuple[LLMToolDeclaration, ...]
    tool_results: tuple[LLMToolResult, ...] = ()
    continuation_id: str | None = None


@dataclass(frozen=True, slots=True)
class LLMResponse:
    kind: Literal["text", "tool_calls"]
    text: str = ""
    tool_calls: tuple[LLMToolCall, ...] = ()
    continuation_id: str | None = None
    input_tokens: int | None = None
    output_tokens: int | None = None
    provider: str = "unknown"
    model: str = "unknown"


class LLMProvider(Protocol):
    name: str
    model: str

    async def complete(self, request: LLMRequest) -> LLMResponse: ...


class LLMProviderFailure(Exception):
    """Safe provider fault with an explicit retryability hint."""

    def __init__(self, message: str, *, retryable: bool = False) -> None:
        super().__init__(message)
        self.retryable = retryable
