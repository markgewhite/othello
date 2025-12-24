"""Abstract base class for LLM providers."""

from __future__ import annotations

import asyncio
import logging
import os
import random
import re
from abc import ABC, abstractmethod
from dataclasses import dataclass

import httpx
from dotenv import load_dotenv

load_dotenv()

logger = logging.getLogger(__name__)

# Module-level semaphore for rate limiting (shared across all providers)
_rate_limit_semaphore: asyncio.Semaphore | None = None
_semaphore_limit: int = 5  # Default concurrent requests


def configure_rate_limit(max_concurrent: int = 5) -> None:
    """
    Configure the global rate limit for API calls.

    Args:
        max_concurrent: Maximum concurrent API requests allowed
    """
    global _rate_limit_semaphore, _semaphore_limit
    _semaphore_limit = max_concurrent
    _rate_limit_semaphore = None  # Reset, will be created on first use


def _get_semaphore() -> asyncio.Semaphore:
    """Get or create the rate limiting semaphore."""
    global _rate_limit_semaphore
    if _rate_limit_semaphore is None:
        _rate_limit_semaphore = asyncio.Semaphore(_semaphore_limit)
    return _rate_limit_semaphore


@dataclass
class LLMResponse:
    """Response from an LLM API call."""

    content: str
    input_tokens: int = 0
    output_tokens: int = 0


class LLMProvider(ABC):
    """
    Abstract base class for LLM providers.

    Provides async methods for Othello gameplay:
    - get_move(): Get a move from the model given game state
    - update_notebook(): Update strategic notebook after a game
    """

    def __init__(
        self,
        model: str,
        temperature: float = 0.7,
        max_tokens: int = 150,
        timeout_seconds: float = 30.0,
    ):
        self.model = model
        self.temperature = temperature
        self.max_tokens = max_tokens
        self.timeout = timeout_seconds
        self._client: httpx.AsyncClient | None = None

    async def __aenter__(self) -> LLMProvider:
        """Async context manager entry."""
        self._client = httpx.AsyncClient(timeout=self.timeout)
        return self

    async def __aexit__(self, exc_type, exc_val, exc_tb) -> None:
        """Async context manager exit."""
        if self._client:
            await self._client.aclose()
            self._client = None

    @property
    def client(self) -> httpx.AsyncClient:
        """Get the HTTP client, creating if needed."""
        if self._client is None:
            self._client = httpx.AsyncClient(timeout=self.timeout)
        return self._client

    @abstractmethod
    def _get_api_key(self) -> str:
        """Get the API key for this provider."""
        pass

    @abstractmethod
    def _get_endpoint(self) -> str:
        """Get the API endpoint for this provider."""
        pass

    @abstractmethod
    def _get_headers(self) -> dict:
        """Get the request headers for this provider."""
        pass

    @abstractmethod
    def _build_payload(
        self,
        system_prompt: str,
        user_prompt: str,
        max_tokens: int | None = None,
    ) -> dict:
        """Build the request payload for this provider."""
        pass

    @abstractmethod
    def _parse_response(self, response_json: dict) -> LLMResponse:
        """Parse the response to extract content and token usage."""
        pass

    async def _make_request(
        self,
        system_prompt: str,
        user_prompt: str,
        max_tokens: int | None = None,
        max_retries: int = 5,
    ) -> LLMResponse:
        """
        Make an API request to the LLM with rate limiting and retry logic.

        Args:
            system_prompt: System message for the model
            user_prompt: User message (the turn prompt)
            max_tokens: Override default max tokens if provided
            max_retries: Maximum retries for rate limit errors

        Returns:
            LLMResponse with content and token usage

        Raises:
            httpx.HTTPStatusError: If the API returns an error after all retries
            httpx.TimeoutException: If the request times out
        """
        payload = self._build_payload(system_prompt, user_prompt, max_tokens)
        semaphore = _get_semaphore()

        for attempt in range(max_retries + 1):
            async with semaphore:
                try:
                    response = await self.client.post(
                        self._get_endpoint(),
                        headers=self._get_headers(),
                        json=payload,
                    )
                    response.raise_for_status()
                    return self._parse_response(response.json())

                except httpx.HTTPStatusError as e:
                    if e.response.status_code == 429 and attempt < max_retries:
                        # Rate limited - parse Retry-After or use exponential backoff
                        retry_after = self._parse_retry_after(e.response)
                        if retry_after is None:
                            # Exponential backoff with jitter: 1s, 2s, 4s, 8s, 16s
                            retry_after = (2 ** attempt) + random.uniform(0, 1)

                        logger.warning(
                            f"Rate limited (429), waiting {retry_after:.1f}s "
                            f"(attempt {attempt + 1}/{max_retries + 1})"
                        )
                        await asyncio.sleep(retry_after)
                        continue
                    raise

    def _parse_retry_after(self, response: httpx.Response) -> float | None:
        """
        Parse the Retry-After header from a response.

        Args:
            response: HTTP response object

        Returns:
            Seconds to wait, or None if header not present/parseable
        """
        retry_after = response.headers.get("Retry-After")
        if retry_after is None:
            return None

        try:
            # Try parsing as seconds (integer)
            return float(retry_after)
        except ValueError:
            # Could be an HTTP date, but we'll fall back to exponential backoff
            return None

    async def get_move(
        self,
        system_prompt: str,
        turn_prompt: str,
    ) -> str:
        """
        Get a move from the model.

        Args:
            system_prompt: System prompt with rules and notebook
            turn_prompt: Turn-specific prompt with board state and legal moves

        Returns:
            Raw response string from the model (needs parsing)
        """
        response = await self._make_request(system_prompt, turn_prompt)
        return response.content

    async def update_notebook(
        self,
        prompt: str,
        max_tokens: int = 600,
    ) -> str:
        """
        Update the strategic notebook after a game.

        Args:
            prompt: Full prompt for notebook update
            max_tokens: Token budget for notebook (default 600 to allow some overflow)

        Returns:
            New notebook content
        """
        # For notebook updates, we use a simple system message
        system = "You are updating your strategic notebook for Othello. Output only the notebook contents."
        response = await self._make_request(system, prompt, max_tokens)
        return response.content


def parse_move(response: str, legal_moves: list[str]) -> str | None:
    """
    Parse a move from an LLM response.

    Attempts to extract algebraic notation (e.g., "D3") from the response.

    Args:
        response: Raw response string from the model
        legal_moves: List of legal moves in algebraic notation

    Returns:
        The parsed move if valid, None otherwise
    """
    # Normalize response
    response = response.strip().upper()

    # Try exact match first (model just responded with the move)
    if response in legal_moves:
        return response

    # Look for coordinate patterns (letter + digit)
    pattern = r'\b([A-H])\s*([1-8])\b'
    matches = re.findall(pattern, response)

    for col, row in matches:
        move = f"{col}{row}"
        if move in legal_moves:
            return move

    # Try finding any legal move mentioned in the response
    for move in legal_moves:
        if move in response:
            return move

    return None
