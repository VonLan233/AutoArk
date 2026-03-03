"""Base LLM client interface and shared data models."""

from __future__ import annotations

import base64
from abc import ABC, abstractmethod
from pathlib import Path
from typing import Optional

from pydantic import BaseModel


class LLMMessage(BaseModel):
    """A single message in a conversation."""

    role: str  # "system", "user", "assistant"
    content: str
    image_base64: Optional[str] = None  # for vision requests
    image_media_type: str = "image/png"


class LLMResponse(BaseModel):
    """Response from an LLM API call."""

    content: str
    model: str = ""
    usage_prompt_tokens: int = 0
    usage_completion_tokens: int = 0
    finish_reason: str = ""


def encode_image_base64(path: str | Path) -> str:
    """Read an image file and return its base64-encoded string."""
    with open(path, "rb") as f:
        return base64.b64encode(f.read()).decode("utf-8")


class BaseLLMClient(ABC):
    """Abstract base class for LLM API clients."""

    @abstractmethod
    async def complete(
        self,
        messages: list[LLMMessage],
        temperature: Optional[float] = None,
        max_tokens: Optional[int] = None,
    ) -> LLMResponse:
        """Send a text completion request."""
        ...

    @abstractmethod
    async def complete_with_image(
        self,
        messages: list[LLMMessage],
        image_path: str | Path,
        prompt: str,
        temperature: Optional[float] = None,
        max_tokens: Optional[int] = None,
    ) -> LLMResponse:
        """Send a completion request with an image for vision analysis."""
        ...
