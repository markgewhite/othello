"""Notebook similarity calculations for convergence detection."""

from __future__ import annotations

import re
from collections import Counter
from typing import List

import numpy as np


def tokenize(text: str) -> List[str]:
    """
    Simple word tokenization for similarity calculation.

    Args:
        text: Text to tokenize

    Returns:
        List of lowercase word tokens
    """
    if not text:
        return []
    # Simple word tokenization: lowercase, split on non-alphanumeric
    words = re.findall(r'\b\w+\b', text.lower())
    return words


def jaccard_similarity(text1: str, text2: str) -> float:
    """
    Calculate Jaccard similarity between two texts.

    Jaccard = |intersection| / |union|

    Args:
        text1: First text
        text2: Second text

    Returns:
        Similarity score between 0 and 1
    """
    tokens1 = set(tokenize(text1))
    tokens2 = set(tokenize(text2))

    if not tokens1 and not tokens2:
        return 1.0  # Both empty = identical
    if not tokens1 or not tokens2:
        return 0.0  # One empty, one not

    intersection = len(tokens1 & tokens2)
    union = len(tokens1 | tokens2)

    return intersection / union


def cosine_similarity(text1: str, text2: str) -> float:
    """
    Calculate cosine similarity between two texts using word vectors.

    Args:
        text1: First text
        text2: Second text

    Returns:
        Similarity score between 0 and 1
    """
    tokens1 = tokenize(text1)
    tokens2 = tokenize(text2)

    if not tokens1 and not tokens2:
        return 1.0
    if not tokens1 or not tokens2:
        return 0.0

    # Create word frequency vectors
    counter1 = Counter(tokens1)
    counter2 = Counter(tokens2)

    # Get all unique words
    all_words = set(counter1.keys()) | set(counter2.keys())

    # Create vectors
    vec1 = np.array([counter1.get(w, 0) for w in all_words])
    vec2 = np.array([counter2.get(w, 0) for w in all_words])

    # Compute cosine similarity
    dot_product = np.dot(vec1, vec2)
    norm1 = np.linalg.norm(vec1)
    norm2 = np.linalg.norm(vec2)

    if norm1 == 0 or norm2 == 0:
        return 0.0

    return dot_product / (norm1 * norm2)


def pairwise_similarity(
    notebooks: List[str],
    method: str = "cosine",
) -> np.ndarray:
    """
    Calculate pairwise similarity matrix for a list of notebooks.

    Args:
        notebooks: List of notebook content strings
        method: Similarity method ("cosine" or "jaccard")

    Returns:
        NxN numpy array of similarity scores
    """
    n = len(notebooks)
    if n == 0:
        return np.array([])

    similarity_fn = cosine_similarity if method == "cosine" else jaccard_similarity

    matrix = np.zeros((n, n))
    for i in range(n):
        matrix[i, i] = 1.0  # Self-similarity is 1
        for j in range(i + 1, n):
            sim = similarity_fn(notebooks[i], notebooks[j])
            matrix[i, j] = sim
            matrix[j, i] = sim

    return matrix


def mean_pairwise_similarity(
    notebooks: List[str],
    method: str = "cosine",
) -> float:
    """
    Calculate mean pairwise similarity (excluding self-similarity).

    Used for convergence detection.

    Args:
        notebooks: List of notebook content strings
        method: Similarity method ("cosine" or "jaccard")

    Returns:
        Mean similarity score between 0 and 1
    """
    n = len(notebooks)
    if n < 2:
        return 0.0

    matrix = pairwise_similarity(notebooks, method)

    # Get upper triangle (excluding diagonal)
    upper_triangle = matrix[np.triu_indices(n, k=1)]

    return float(np.mean(upper_triangle))
