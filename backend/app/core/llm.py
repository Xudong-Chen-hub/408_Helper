"""
DeepSeek LLM client — OpenAI-compatible SDK with streaming support.
"""
from openai import OpenAI
from app.config import settings

_client: OpenAI | None = None


def get_llm_client() -> OpenAI:
    global _client
    if _client is None:
        _client = OpenAI(
            api_key=settings.DEEPSEEK_API_KEY,
            base_url=settings.DEEPSEEK_BASE_URL,
        )
    return _client


def chat_complete(
    messages: list[dict],
    temperature: float = 0.2,
    max_tokens: int = 2048,
) -> str:
    """Non-streaming chat completion. Returns the full response text."""
    client = get_llm_client()
    response = client.chat.completions.create(
        model="deepseek-chat",
        messages=messages,
        temperature=temperature,
        max_tokens=max_tokens,
    )
    return response.choices[0].message.content or ""


def chat_stream(
    messages: list[dict],
    temperature: float = 0.2,
    max_tokens: int = 2048,
):
    """
    Streaming chat completion generator.
    Yields text chunks as they arrive from the API.
    """
    client = get_llm_client()
    stream = client.chat.completions.create(
        model="deepseek-chat",
        messages=messages,
        temperature=temperature,
        max_tokens=max_tokens,
        stream=True,
    )
    for chunk in stream:
        if chunk.choices[0].delta.content:
            yield chunk.choices[0].delta.content
