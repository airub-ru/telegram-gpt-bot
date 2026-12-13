"""Запросы к нейросетям через OpenAI-совместимый API airub."""

from collections.abc import AsyncIterator

from openai import AsyncOpenAI


class LLM:
    def __init__(self, api_key: str, base_url: str, system_prompt: str) -> None:
        self.client = AsyncOpenAI(api_key=api_key, base_url=base_url)
        self.system_prompt = system_prompt

    async def stream(self, model: str, history: list[dict]) -> AsyncIterator[str]:
        """Отдаёт ответ модели по кускам, по мере генерации."""
        messages = [{"role": "system", "content": self.system_prompt}, *history]
        stream = await self.client.chat.completions.create(model=model, messages=messages, stream=True)
        async for chunk in stream:
            if chunk.choices and chunk.choices[0].delta.content:
                yield chunk.choices[0].delta.content
