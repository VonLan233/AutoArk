"""Factory for creating LLM clients based on configuration."""

from __future__ import annotations

from loguru import logger

from autoark.core.config import LLMConfig
from autoark.llm.base import BaseLLMClient


def create_llm_client(config: LLMConfig) -> BaseLLMClient:
    """Create an LLM client based on the configuration.

    Routing logic:
    - backend="local" -> OpenAIClient (local vLLM/Ollama/TGI)
    - backend="api" + model starts with "claude" -> AnthropicClient
    - backend="api" + any other model -> OpenAIClient
    """
    if config.backend == "local":
        from autoark.llm.openai_client import OpenAIClient

        logger.info(f"Creating local OpenAI-compatible client -> {config.local_url}")
        return OpenAIClient(config)

    if config.model.startswith("claude"):
        from autoark.llm.anthropic_client import AnthropicClient

        logger.info(f"Creating Anthropic client for model: {config.model}")
        return AnthropicClient(config)

    from autoark.llm.openai_client import OpenAIClient

    logger.info(f"Creating OpenAI client for model: {config.model}")
    return OpenAIClient(config)
