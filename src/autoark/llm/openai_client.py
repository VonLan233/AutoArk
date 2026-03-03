"""OpenAI-compatible LLM client.

Works with cloud OpenAI, local vLLM, Ollama, and any OpenAI-compatible API.
"""

from __future__ import annotations

from pathlib import Path
from typing import Optional

from loguru import logger

from autoark.core.config import LLMConfig
from autoark.llm.base import (
    BaseLLMClient,
    LLMMessage,
    LLMResponse,
    encode_image_base64,
)


class OpenAIClient(BaseLLMClient):
    """Client for OpenAI and OpenAI-compatible APIs (vLLM, Ollama, TGI)."""

    def __init__(self, config: LLMConfig) -> None:
        try:
            from openai import AsyncOpenAI
        except ImportError:
            raise ImportError(
                "openai package required. Install with: uv pip install 'autoark[llm]'"
            )

        self.config = config
        if config.backend == "local":
            base_url = config.local_url
            api_key = config.api_key or "not-needed"
        else:
            base_url = config.base_url or "https://api.openai.com/v1"
            api_key = config.api_key
            if not api_key:
                raise ValueError("api_key required for cloud OpenAI")

        self._client = AsyncOpenAI(api_key=api_key, base_url=base_url)
        logger.info(f"OpenAI client initialized: model={config.model}, base_url={base_url}")

    async def complete(
        self,
        messages: list[LLMMessage],
        temperature: Optional[float] = None,
        max_tokens: Optional[int] = None,
    ) -> LLMResponse:
        api_messages = []
        for msg in messages:
            api_messages.append({"role": msg.role, "content": msg.content})

        response = await self._client.chat.completions.create(
            model=self.config.model,
            messages=api_messages,
            temperature=temperature if temperature is not None else self.config.temperature,
            max_tokens=max_tokens or self.config.max_tokens,
        )

        choice = response.choices[0]
        usage = response.usage
        return LLMResponse(
            content=choice.message.content or "",
            model=response.model,
            usage_prompt_tokens=usage.prompt_tokens if usage else 0,
            usage_completion_tokens=usage.completion_tokens if usage else 0,
            finish_reason=choice.finish_reason or "",
        )

    async def complete_with_image(
        self,
        messages: list[LLMMessage],
        image_path: str | Path,
        prompt: str,
        temperature: Optional[float] = None,
        max_tokens: Optional[int] = None,
    ) -> LLMResponse:
        image_b64 = encode_image_base64(image_path)

        api_messages = []
        for msg in messages:
            api_messages.append({"role": msg.role, "content": msg.content})

        # Add vision message
        api_messages.append({
            "role": "user",
            "content": [
                {
                    "type": "image_url",
                    "image_url": {
                        "url": f"data:image/png;base64,{image_b64}",
                    },
                },
                {"type": "text", "text": prompt},
            ],
        })

        response = await self._client.chat.completions.create(
            model=self.config.model,
            messages=api_messages,
            temperature=temperature if temperature is not None else self.config.temperature,
            max_tokens=max_tokens or self.config.max_tokens,
        )

        choice = response.choices[0]
        usage = response.usage
        return LLMResponse(
            content=choice.message.content or "",
            model=response.model,
            usage_prompt_tokens=usage.prompt_tokens if usage else 0,
            usage_completion_tokens=usage.completion_tokens if usage else 0,
            finish_reason=choice.finish_reason or "",
        )
