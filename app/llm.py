from collections.abc import AsyncIterator
from functools import cache

from openai import AsyncOpenAI, OpenAIError

from app.config import require_env


class LLMError(RuntimeError):
    pass


@cache
def _client() -> AsyncOpenAI:
    return AsyncOpenAI(
        api_key=require_env("LLM_API_KEY"),
        base_url=require_env("LLM_BASE_URL"),
        timeout=4.8,
        max_retries=0,
    )


async def stream_reply(instructions: str, history: list[dict[str, str]]) -> AsyncIterator[str]:
    try:
        stream = await _client().chat.completions.create(
            model=require_env("LLM_MODEL"),
            messages=[{"role": "system", "content": instructions}, *history],
            stream=True,
        )
        async with stream:
            async for chunk in stream:
                if chunk.choices and chunk.choices[0].delta.content:
                    yield chunk.choices[0].delta.content
    except OpenAIError as error:
        raise LLMError(f"LLM request failed: {error}") from error
