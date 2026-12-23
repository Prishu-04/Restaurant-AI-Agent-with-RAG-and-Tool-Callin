import httpx
import pytest

from app.adapters.outbound.llm.ollama import OllamaProvider
from app.application.ports.llm_provider import LLMProviderFailure, LLMRequest


def request() -> LLMRequest:
    return LLMRequest("system", "hello", ())


@pytest.mark.asyncio
async def test_ollama_checks_tool_capability_before_chat() -> None:
    paths: list[str] = []

    async def handler(request: httpx.Request) -> httpx.Response:
        paths.append(request.url.path)
        if request.url.path == "/api/show":
            return httpx.Response(200, json={"capabilities": ["completion", "tools"]})
        return httpx.Response(200, json={"message": {"role": "assistant", "content": "hello"}})

    provider = OllamaProvider("http://ollama.test", "qwen3")
    await provider._client.aclose()
    provider._client = httpx.AsyncClient(
        base_url="http://ollama.test", transport=httpx.MockTransport(handler)
    )
    try:
        response = await provider.complete(request())
    finally:
        await provider.close()

    assert response.kind == "text" and response.text == "hello"
    assert paths == ["/api/show", "/api/chat"]


@pytest.mark.asyncio
async def test_ollama_refuses_model_without_tool_capability() -> None:
    async def handler(_request: httpx.Request) -> httpx.Response:
        return httpx.Response(200, json={"capabilities": ["completion"]})

    provider = OllamaProvider("http://ollama.test", "text-only")
    await provider._client.aclose()
    provider._client = httpx.AsyncClient(
        base_url="http://ollama.test", transport=httpx.MockTransport(handler)
    )
    try:
        with pytest.raises(LLMProviderFailure, match="does not advertise"):
            await provider.complete(request())
    finally:
        await provider.close()
