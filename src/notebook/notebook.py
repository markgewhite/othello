"""Notebook management for strategic learning."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import List

import tiktoken


@dataclass
class Notebook:
    """
    Strategic notebook for an Othello agent.

    Tracks content, token count, and history of updates.
    """

    content: str = ""
    token_budget: int = 500
    _history: List[str] = field(default_factory=list)
    _encoder: tiktoken.Encoding = field(
        default_factory=lambda: tiktoken.get_encoding("cl100k_base"),
        repr=False,
    )

    def __post_init__(self):
        # Store initial content in history
        if self.content:
            self._history.append(self.content)

    @property
    def token_count(self) -> int:
        """Get the current token count of the notebook content."""
        if not self.content:
            return 0
        return len(self._encoder.encode(self.content))

    @property
    def is_empty(self) -> bool:
        """Check if the notebook is empty."""
        return not self.content or self.content.strip() == ""

    @property
    def history(self) -> List[str]:
        """Get the history of notebook contents (immutable copy)."""
        return list(self._history)

    @property
    def update_count(self) -> int:
        """Get the number of times the notebook has been updated."""
        return len(self._history)

    def update(self, new_content: str) -> bool:
        """
        Update the notebook with new content.

        If the new content exceeds the token budget, it will be truncated.

        Args:
            new_content: The new notebook content

        Returns:
            True if content was accepted (possibly truncated),
            False if content was empty
        """
        new_content = new_content.strip()
        if not new_content:
            return False

        # Check token count and truncate if necessary
        tokens = self._encoder.encode(new_content)
        if len(tokens) > self.token_budget:
            # Truncate to budget
            tokens = tokens[: self.token_budget]
            new_content = self._encoder.decode(tokens)

        self.content = new_content
        self._history.append(new_content)
        return True

    def copy(self) -> Notebook:
        """Create a copy of this notebook (for offspring)."""
        new_notebook = Notebook(
            content=self.content,
            token_budget=self.token_budget,
        )
        # Copy history
        new_notebook._history = list(self._history)
        return new_notebook

    def __str__(self) -> str:
        if self.is_empty:
            return "(empty notebook)"
        return self.content


def count_tokens(text: str, encoding: str = "cl100k_base") -> int:
    """
    Count tokens in a text string.

    Args:
        text: Text to count tokens in
        encoding: Tiktoken encoding name (default: cl100k_base for GPT-4)

    Returns:
        Number of tokens
    """
    if not text:
        return 0
    encoder = tiktoken.get_encoding(encoding)
    return len(encoder.encode(text))
