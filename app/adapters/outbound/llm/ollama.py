"""Ollama HTTP adapter with a mandatory advertised tool-capability check."""

import json
from typing import Any
from uuid import uuid4

import httpx

from app.application.ports.llm_provider import LLMRequest, LLMResponse, LLMToolCall


class OllamaProvider:
    name = "ollama"

    def __init__(self, base_url: str, model: str, timeout_seconds: float = 20) -> None:
        self.base_url = base_url.rstrip("/")
        self.model = model
        self._client = httpx.AsyncClient(base_url=self.base_url, timeout=timeout_seconds)
        self._capability_checked = False

    async def _ensure_tool_capability(self) -> None:
        if self._capability_checked:
            return
        from app.application.ports.llm_provider import LLMProviderFailure

        try:
            response = await self._client.post("/api/show", json={"model": self.model})
            response.raise_for_status()
            capabilities = response.json().get("capabilities", [])
        except Exception as error:
            raise LLMProviderFailure("Could not verify Ollama model tool capability.") from error
        if "tools" not in capabilities:
            raise LLMProviderFailure(
                f"Ollama model '{self.model}' does not advertise structured tool calling."
            )
        self._capability_checked = True

    async def complete(self, request: LLMRequest) -> LLMResponse:
        from app.application.ports.llm_provider import LLMProviderFailure

        await self._ensure_tool_capability()
        if request.continuation_id:
            try:
                messages: list[dict[str, Any]] = json.loads(request.continuation_id)
            except (TypeError, ValueError) as error:
                raise LLMProviderFailure("Ollama conversation state is invalid.") from error
            for item in request.tool_results:
                messages.append(
                    {
                        "role": "tool",
                        "tool_name": item.name,
                        "content": json.dumps(item.result, ensure_ascii=False),
                    }
                )
        else:
            messages = [
                {"role": "system", "content": request.system_instruction},
                {"role": "user", "content": request.user_message},
            ]
        tools = [
            {
                "type": "function",
                "function": {
                    "name": item.name,
                    "description": item.description,
                    "parameters": item.parameters,
                },
            }
            for item in request.tools
        ]
        try:
            response = await self._client.post(
                "/api/chat",
                json={"model": self.model, "messages": messages, "tools": tools, "stream": False},
            )
            response.raise_for_status()
            payload = response.json()
        except Exception as error:
            status = getattr(getattr(error, "response", None), "status_code", None)
            raise LLMProviderFailure(
                "Ollama request failed.",
                retryable=status == 429 or status >= 500 if status else False,
            ) from error
        message = payload.get("message", {})
        raw_calls = message.get("tool_calls") or []
        messages.append(message)
        calls = tuple(
            LLMToolCall(
                str(uuid4()),
                str(item.get("function", {}).get("name", "")),
                dict(item.get("function", {}).get("arguments") or {}),
            )
            for item in raw_calls
        )
        continuation = json.dumps(messages, ensure_ascii=False) if calls else None
        return LLMResponse(
            "tool_calls" if calls else "text",
            text=message.get("content", ""),
            tool_calls=calls,
            continuation_id=continuation,
            input_tokens=payload.get("prompt_eval_count"),
            output_tokens=payload.get("eval_count"),
            provider=self.name,
            model=self.model,
        )

    async def close(self) -> None:
        await self._client.aclose()
