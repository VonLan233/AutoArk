"""Tests for LLM client factory, message formatting, and base64 encoding."""

import base64
from unittest.mock import patch

import pytest

from autoark.core.config import LLMConfig
from autoark.llm.base import LLMMessage, LLMResponse, encode_image_base64
from autoark.llm.client_factory import create_llm_client
from autoark.llm.prompts import (
    BATTLE_SYSTEM_PROMPT,
    build_battle_messages,
    build_cc_messages,
    format_battle_state,
)
from autoark.models import (
    BattleMetrics,
    BattleState,
    CCContract,
    CCPreBattleState,
)


class TestBase64Encoding:
    def test_encode_image(self, tmp_path):
        img_path = tmp_path / "test.png"
        img_path.write_bytes(b"\x89PNG\r\n\x1a\n" + b"\x00" * 100)

        result = encode_image_base64(img_path)
        decoded = base64.b64decode(result)
        assert decoded[:4] == b"\x89PNG"


class TestLLMMessage:
    def test_basic_message(self):
        msg = LLMMessage(role="user", content="hello")
        assert msg.role == "user"
        assert msg.content == "hello"
        assert msg.image_base64 is None

    def test_message_with_image(self):
        msg = LLMMessage(
            role="user",
            content="analyze",
            image_base64="abc123",
            image_media_type="image/jpeg",
        )
        assert msg.image_base64 == "abc123"
        assert msg.image_media_type == "image/jpeg"


class TestLLMResponse:
    def test_response(self):
        resp = LLMResponse(
            content="Hello!",
            model="gpt-4",
            usage_prompt_tokens=10,
            usage_completion_tokens=5,
            finish_reason="stop",
        )
        assert resp.content == "Hello!"
        assert resp.usage_prompt_tokens == 10


class TestClientFactory:
    def test_local_backend_creates_openai_client(self):
        config = LLMConfig(backend="local", model="llama-3")
        with patch("autoark.llm.openai_client.OpenAIClient.__init__", return_value=None):
            client = create_llm_client(config)
            assert client.__class__.__name__ == "OpenAIClient"

    def test_claude_model_creates_anthropic_client(self):
        config = LLMConfig(backend="api", model="claude-sonnet-4-20250514", api_key="test-key")
        with patch("autoark.llm.anthropic_client.AnthropicClient.__init__", return_value=None):
            client = create_llm_client(config)
            assert client.__class__.__name__ == "AnthropicClient"

    def test_gpt_model_creates_openai_client(self):
        config = LLMConfig(backend="api", model="gpt-4o", api_key="test-key")
        with patch("autoark.llm.openai_client.OpenAIClient.__init__", return_value=None):
            client = create_llm_client(config)
            assert client.__class__.__name__ == "OpenAIClient"


class TestPrompts:
    def test_format_battle_state(self):
        state = BattleState(
            metrics=BattleMetrics(dp=20, hp=3, kills_current=5, kills_total=30),
        )
        text = format_battle_state(state)
        assert "DP=20" in text

    def test_build_battle_messages(self):
        state = BattleState(
            metrics=BattleMetrics(dp=15, hp=3),
        )
        messages = build_battle_messages(state, user_instruction="Deploy Myrtle first")
        assert len(messages) == 2
        assert messages[0].role == "system"
        assert messages[0].content == BATTLE_SYSTEM_PROMPT
        assert "DP=15" in messages[1].content
        assert "Deploy Myrtle first" in messages[1].content

    def test_build_cc_messages(self):
        state = CCPreBattleState(
            map_name="Broken Path",
            total_risk=8,
            selected_contracts=[
                CCContract(name="ATK +50%", risk_level=2),
            ],
        )
        messages = build_cc_messages(state, target_risk=10)
        assert len(messages) == 2
        assert "Target risk level: 10" in messages[1].content
        assert "Broken Path" in messages[1].content
