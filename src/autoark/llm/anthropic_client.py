"""Anthropic Claude LLM client."""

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


class AnthropicClient(BaseLLMClient):
    """Client for Anthropic Claude API."""

    def __init__(self, config: LLMConfig) -> None:
        try:
            from anthropic import AsyncAnthropic
        except ImportError:
            raise ImportError(
                "anthropic package required. Install with: uv pip install 'autoark[llm]'"
            )

        self.config = config
        if not config.api_key:
            raise ValueError("api_key required for Anthropic API")

        self._client = AsyncAnthropic(api_key=config.api_key)
        logger.info(f"Anthropic client initialized: model={config.model}")

    async def complete(
        self,
        messages: list[LLMMessage],
        temperature: Optional[float] = None,
        max_tokens: Optional[int] = None,
    ) -> LLMResponse:
        # Separate system message from conversation
        system_text = ""
        api_messages = []
        for msg in messages:
            if msg.role == "system":
                system_text = msg.content
            else:
                api_messages.append({"role": msg.role, "content": msg.content})

        kwargs = {
            "model": self.config.model,
            "messages": api_messages,
            "temperature": temperature if temperature is not None else self.config.temperature,
            "max_tokens": max_tokens or self.config.max_tokens,
        }
        if system_text:
            kwargs["system"] = system_text

        response = await self._client.messages.create(**kwargs)

        content = ""
        for block in response.content:
            if block.type == "text":
                content += block.text

        return LLMResponse(
            content=content,
            model=response.model,
            usage_prompt_tokens=response.usage.input_tokens,
            usage_completion_tokens=response.usage.output_tokens,
            finish_reason=response.stop_reason or "",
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

        # Determine media type from extension
        ext = Path(image_path).suffix.lower()
        media_type_map = {
            ".png": "image/png",
            ".jpg": "image/jpeg",
            ".jpeg": "image/jpeg",
            ".gif": "image/gif",
            ".webp": "image/webp",
        }
        media_type = media_type_map.get(ext, "image/png")

        system_text = ""
        api_messages = []
        for msg in messages:
            if msg.role == "system":
                system_text = msg.content
            else:
                api_messages.append({"role": msg.role, "content": msg.content})

        # Add vision message with Anthropic's format
        api_messages.append({
            "role": "user",
            "content": [
                {
                    "type": "image",
                    "source": {
                        "type": "base64",
                        "media_type": media_type,
                        "data": image_b64,
                    },
                },
                {"type": "text", "text": prompt},
            ],
        })

        kwargs = {
            "model": self.config.model,
            "messages": api_messages,
            "temperature": temperature if temperature is not None else self.config.temperature,
            "max_tokens": max_tokens or self.config.max_tokens,
        }
        if system_text:
            kwargs["system"] = system_text

        response = await self._client.messages.create(**kwargs)

        content = ""
        for block in response.content:
            if block.type == "text":
                content += block.text

        return LLMResponse(
            content=content,
            model=response.model,
            usage_prompt_tokens=response.usage.input_tokens,
            usage_completion_tokens=response.usage.output_tokens,
            finish_reason=response.stop_reason or "",
        )
