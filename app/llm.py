from collections.abc import Iterator

from openai import OpenAI, OpenAIError

from app.config import require_env


class LLMError(RuntimeError):
    pass


def stream_reply(instructions: str, user_text: str) -> Iterator[str]:
    client = OpenAI(
        api_key=require_env("LLM_API_KEY"),
        base_url=require_env("LLM_BASE_URL"),
        timeout=15,
        max_retries=1,
    )
    model = require_env("LLM_MODEL")
    try:
        chunks = client.chat.completions.create(
            model=model,
            messages=[
                {"role": "system", "content": instructions},
                {"role": "user", "content": user_text},
            ],
            stream=True,
        )
        for chunk in chunks:
            if chunk.choices and chunk.choices[0].delta.content:
                yield chunk.choices[0].delta.content
    except OpenAIError as error:
        raise LLMError(f"LLM request failed: {error}") from error