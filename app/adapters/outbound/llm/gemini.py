"""Google Gen AI adapter using the current Interactions API."""

from typing import Any

from app.application.ports.llm_provider import LLMRequest, LLMResponse, LLMToolCall


class GeminiProvider:
    name = "gemini"

    def __init__(self, api_key: str | None, model: str) -> None:
        self._api_key = api_key
        self.model = model
        self._client = None

    async def complete(self, request: LLMRequest) -> LLMResponse:
        if not self._api_key:
            from app.application.ports.llm_provider import LLMProviderFailure

            raise LLMProviderFailure("Gemini API key is not configured.")
        from google import genai

        if self._client is None:
            self._client = genai.Client(api_key=self._api_key).aio
        tools = [
            {
                "type": "function",
                "name": item.name,
                "description": item.description,
                "parameters": item.parameters,
            }
            for item in request.tools
        ]
        kwargs: dict[str, Any] = {
            "model": self.model,
            "system_instruction": request.system_instruction,
            "tools": tools or None,
            "store": True,
        }
        if request.continuation_id:
            kwargs["previous_interaction_id"] = request.continuation_id
            kwargs["input"] = [
                {
                    "type": "function_result",
                    "name": item.name,
                    "call_id": item.call_id,
                    "result": item.result,
                }
                for item in request.tool_results
            ]
        else:
            kwargs["input"] = request.user_message
        try:
            interaction = await self._client.interactions.create(**kwargs)
        except Exception as error:
            from app.application.ports.llm_provider import LLMProviderFailure

            code = getattr(error, "status_code", None) or getattr(error, "code", None)
            retryable = code == 429 or (isinstance(code, int) and code >= 500)
            raise LLMProviderFailure("Gemini request failed.", retryable=retryable) from error
        calls = tuple(
            LLMToolCall(str(step.id), str(step.name), dict(step.arguments or {}))
            for step in (interaction.steps or ())
            if step.type == "function_call"
        )
        usage = getattr(interaction, "usage", None)
        if calls:
            return LLMResponse(
                "tool_calls",
                tool_calls=calls,
                continuation_id=str(interaction.id),
                input_tokens=getattr(usage, "total_input_tokens", None),
                output_tokens=getattr(usage, "total_output_tokens", None),
                provider=self.name,
                model=self.model,
            )
        return LLMResponse(
            "text",
            text=interaction.output_text or "",
            input_tokens=getattr(usage, "total_input_tokens", None),
            output_tokens=getattr(usage, "total_output_tokens", None),
            provider=self.name,
            model=self.model,
        )

    async def close(self) -> None:
        if self._client is not None:
            await self._client.aclose()
            self._client = None
