"""Talks to any OpenAI-compatible server, e.g. a local Ollama."""
from openai import AsyncOpenAI

import config


class LLM:
    def __init__(self, model=config.LLM_MODEL):
        self.client = AsyncOpenAI(base_url=config.LLM_BASE_URL, api_key=config.LLM_API_KEY)
        self.model = model

    async def complete(self, system, messages, tools):
        resp = await self.client.chat.completions.create(
            model=self.model,
            messages=[{"role": "system", "content": system}, *messages],
            tools=tools or None,
            temperature=0,
        )
        msg = resp.choices[0].message.model_dump(exclude_none=True)
        msg.setdefault("content", "")
        return msg
