"""Model registry and factory functions."""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from .base import LLMProvider

# Available models by provider
AVAILABLE_MODELS = {
    "openai": {
        "default": "gpt-4o-mini",
        "models": [
            "gpt-4o",
            "gpt-4o-mini",
            "gpt-4-turbo",
            "gpt-4",
            "gpt-3.5-turbo",
            # Older models for experiments
            "gpt-3.5-turbo-0125",
            "gpt-3.5-turbo-1106",
        ],
    },
    "anthropic": {
        "default": "claude-sonnet-4-20250514",
        "models": [
            "claude-sonnet-4-20250514",
            "claude-haiku-4-5-20251001",
            "claude-3-5-sonnet-20241022",
            "claude-3-5-haiku-20241022",
        ],
    },
    "google": {
        "default": "gemini-1.5-flash",
        "models": [
            "gemini-1.5-pro",
            "gemini-1.5-flash",
            "gemini-1.5-flash-8b",
        ],
    },
}


def create_provider(
    provider: str,
    model: str | None = None,
    temperature: float = 0.7,
    max_tokens: int = 150,
    timeout_seconds: float = 30.0,
) -> "LLMProvider":
    """
    Factory function to create an LLM provider instance.

    Args:
        provider: Provider name ("openai", "anthropic", "google")
        model: Model name, or None for provider default
        temperature: Sampling temperature
        max_tokens: Maximum response tokens
        timeout_seconds: Request timeout

    Returns:
        LLMProvider instance

    Raises:
        ValueError: If provider is unknown
    """
    provider = provider.lower()

    if provider not in AVAILABLE_MODELS:
        raise ValueError(
            f"Unknown provider: {provider}. "
            f"Available: {list(AVAILABLE_MODELS.keys())}"
        )

    if model is None:
        model = AVAILABLE_MODELS[provider]["default"]

    if provider == "openai":
        from .openai_provider import OpenAIProvider

        return OpenAIProvider(
            model=model,
            temperature=temperature,
            max_tokens=max_tokens,
            timeout_seconds=timeout_seconds,
        )

    elif provider == "anthropic":
        from .anthropic_provider import AnthropicProvider

        return AnthropicProvider(
            model=model,
            temperature=temperature,
            max_tokens=max_tokens,
            timeout_seconds=timeout_seconds,
        )

    elif provider == "google":
        from .google_provider import GoogleProvider

        return GoogleProvider(
            model=model,
            temperature=temperature,
            max_tokens=max_tokens,
            timeout_seconds=timeout_seconds,
        )

    # Should never reach here due to earlier check
    raise ValueError(f"Unknown provider: {provider}")


def list_models(provider: str | None = None) -> dict | list[str]:
    """
    List available models.

    Args:
        provider: Specific provider, or None for all

    Returns:
        Dict of provider -> models if no provider specified,
        otherwise list of models for the specified provider
    """
    if provider is None:
        return {p: info["models"] for p, info in AVAILABLE_MODELS.items()}

    provider = provider.lower()
    if provider not in AVAILABLE_MODELS:
        raise ValueError(f"Unknown provider: {provider}")

    return AVAILABLE_MODELS[provider]["models"]
