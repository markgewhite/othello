"""Anthropic API provider implementation."""

from __future__ import annotations

import os

from .base import LLMProvider, LLMResponse


class AnthropicProvider(LLMProvider):
    """Anthropic API provider for Claude models."""

    def __init__(
        self,
        model: str = "claude-sonnet-4-20250514",
        temperature: float = 0.7,
        max_tokens: int = 150,
        timeout_seconds: float = 30.0,
    ):
        super().__init__(model, temperature, max_tokens, timeout_seconds)

    def _get_api_key(self) -> str:
        key = os.environ.get("ANTHROPIC_API_KEY")
        if not key:
            raise ValueError("ANTHROPIC_API_KEY not found in environment")
        return key

    def _get_endpoint(self) -> str:
        return "https://api.anthropic.com/v1/messages"

    def _get_headers(self) -> dict:
        return {
            "x-api-key": self._get_api_key(),
            "anthropic-version": "2023-06-01",
            "Content-Type": "application/json",
        }

    def _build_payload(
        self,
        system_prompt: str,
        user_prompt: str,
        max_tokens: int | None = None,
    ) -> dict:
        return {
            "model": self.model,
            "system": system_prompt,
            "messages": [{"role": "user", "content": user_prompt}],
            "temperature": self.temperature,
            "max_tokens": max_tokens or self.max_tokens,
        }

    def _parse_response(self, response_json: dict) -> LLMResponse:
        content = response_json["content"][0]["text"]

        usage = response_json.get("usage", {})
        input_tokens = usage.get("input_tokens", 0)
        output_tokens = usage.get("output_tokens", 0)

        return LLMResponse(
            content=content,
            input_tokens=input_tokens,
            output_tokens=output_tokens,
        )
