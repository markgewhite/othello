"""Google Gemini API provider implementation."""

from __future__ import annotations

import os

from .base import LLMProvider, LLMResponse


class GoogleProvider(LLMProvider):
    """Google API provider for Gemini models."""

    def __init__(
        self,
        model: str = "gemini-1.5-flash",
        temperature: float = 0.7,
        max_tokens: int = 150,
        timeout_seconds: float = 30.0,
    ):
        super().__init__(model, temperature, max_tokens, timeout_seconds)

    def _get_api_key(self) -> str:
        key = os.environ.get("GOOGLE_API_KEY")
        if not key:
            raise ValueError("GOOGLE_API_KEY not found in environment")
        return key

    def _get_endpoint(self) -> str:
        return f"https://generativelanguage.googleapis.com/v1beta/models/{self.model}:generateContent"

    def _get_headers(self) -> dict:
        return {
            "x-goog-api-key": self._get_api_key(),
            "Content-Type": "application/json",
        }

    def _build_payload(
        self,
        system_prompt: str,
        user_prompt: str,
        max_tokens: int | None = None,
    ) -> dict:
        # Gemini uses a different format - system instruction + contents
        return {
            "systemInstruction": {
                "parts": [{"text": system_prompt}]
            },
            "contents": [
                {
                    "role": "user",
                    "parts": [{"text": user_prompt}],
                }
            ],
            "generationConfig": {
                "temperature": self.temperature,
                "maxOutputTokens": max_tokens or self.max_tokens,
            },
        }

    def _parse_response(self, response_json: dict) -> LLMResponse:
        content = response_json["candidates"][0]["content"]["parts"][0]["text"]

        usage = response_json.get("usageMetadata", {})
        input_tokens = usage.get("promptTokenCount", 0)
        output_tokens = usage.get("candidatesTokenCount", 0)

        return LLMResponse(
            content=content,
            input_tokens=input_tokens,
            output_tokens=output_tokens,
        )
