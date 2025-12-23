"""Generation management - models, selection, and reproduction."""

from __future__ import annotations

import asyncio
import logging
from dataclasses import dataclass, field
from typing import Dict, List, Optional

from src.models.base import LLMProvider
from src.models.registry import create_provider
from src.notebook.notebook import Notebook
from src.tournament.scheduler import RoundRobinScheduler
from src.tournament.match import play_match, MatchResult, GameRecord

logger = logging.getLogger(__name__)


@dataclass
class ModelStats:
    """Statistics for a model within a generation."""

    wins: int = 0
    losses: int = 0
    draws: int = 0

    @property
    def total_games(self) -> int:
        return self.wins + self.losses + self.draws

    @property
    def win_rate(self) -> float:
        """Win rate as (wins + 0.5 * draws) / total."""
        if self.total_games == 0:
            return 0.0
        return (self.wins + 0.5 * self.draws) / self.total_games

    def record_result(self, won: bool, draw: bool = False) -> None:
        """Record a game result."""
        if draw:
            self.draws += 1
        elif won:
            self.wins += 1
        else:
            self.losses += 1


@dataclass
class TournamentModel:
    """
    A model participating in the tournament.

    Combines an LLM provider with a notebook and tournament metadata.
    """

    model_id: str
    provider: LLMProvider
    notebook: Notebook
    generation: int
    parent_id: Optional[str] = None
    ancestor_id: Optional[str] = None
    stats: ModelStats = field(default_factory=ModelStats)

    def __post_init__(self):
        # If no ancestor, this is a root model
        if self.ancestor_id is None:
            self.ancestor_id = self.model_id

    @property
    def rank(self) -> float:
        """Ranking score (higher is better)."""
        return self.stats.win_rate

    def create_offspring(self, new_id: str, new_generation: int) -> TournamentModel:
        """
        Create an offspring model with inherited notebook.

        Args:
            new_id: ID for the new model
            new_generation: Generation number for the offspring

        Returns:
            New TournamentModel with copied notebook
        """
        return TournamentModel(
            model_id=new_id,
            provider=self.provider,  # Share provider instance
            notebook=self.notebook.copy(),
            generation=new_generation,
            parent_id=self.model_id,
            ancestor_id=self.ancestor_id,
        )


def format_model_id(model_num: int, generation: int) -> str:
    """
    Format a model ID.

    Args:
        model_num: Model number within generation (1-indexed)
        generation: Generation number (1-indexed)

    Returns:
        Model ID like "M01G01"
    """
    return f"M{model_num:02d}G{generation:02d}"


def create_initial_population(
    n_models: int,
    generation: int,
    provider_name: str,
    model_name: str,
    temperature: float = 0.7,
    max_tokens: int = 150,
    timeout_seconds: float = 30.0,
    notebook_budget: int = 500,
) -> List[TournamentModel]:
    """
    Create the initial population of models.

    Args:
        n_models: Number of models to create
        generation: Generation number (usually 1)
        provider_name: LLM provider name
        model_name: Model name
        temperature: Sampling temperature
        max_tokens: Max response tokens
        timeout_seconds: Request timeout
        notebook_budget: Token budget for notebooks

    Returns:
        List of TournamentModel instances
    """
    models = []
    for i in range(n_models):
        model_id = format_model_id(i + 1, generation)

        # Create provider instance (each model gets its own)
        provider = create_provider(
            provider=provider_name,
            model=model_name,
            temperature=temperature,
            max_tokens=max_tokens,
            timeout_seconds=timeout_seconds,
        )

        # Create empty notebook
        notebook = Notebook(token_budget=notebook_budget)

        model = TournamentModel(
            model_id=model_id,
            provider=provider,
            notebook=notebook,
            generation=generation,
        )
        models.append(model)

    return models


def select_survivors(
    models: List[TournamentModel],
    n_survivors: int,
) -> List[TournamentModel]:
    """
    Select the top-performing models.

    Args:
        models: List of models with stats
        n_survivors: Number of models to select

    Returns:
        Top n models by win rate
    """
    sorted_models = sorted(models, key=lambda m: m.rank, reverse=True)
    return sorted_models[:n_survivors]


def reproduce_population(
    survivors: List[TournamentModel],
    target_population: int,
    new_generation: int,
) -> List[TournamentModel]:
    """
    Reproduce survivors to restore population size.

    Each survivor produces offspring until target population is reached.
    Offspring inherit the parent's notebook content.

    Args:
        survivors: List of surviving models
        target_population: Target population size
        new_generation: Generation number for offspring

    Returns:
        New population of TournamentModel instances
    """
    if not survivors:
        raise ValueError("No survivors to reproduce from")

    new_population = []
    model_num = 1

    # Keep duplicating survivors until we reach target
    survivor_idx = 0
    while len(new_population) < target_population:
        parent = survivors[survivor_idx % len(survivors)]
        new_id = format_model_id(model_num, new_generation)

        offspring = parent.create_offspring(new_id, new_generation)
        new_population.append(offspring)

        model_num += 1
        survivor_idx += 1

    return new_population


@dataclass
class GenerationResult:
    """Results from running one generation."""

    generation_num: int
    models: List[TournamentModel]
    matches: List[MatchResult]
    all_games: List[GameRecord]

    @property
    def top_model(self) -> TournamentModel:
        """Get the top-performing model."""
        return max(self.models, key=lambda m: m.rank)

    @property
    def mean_win_rate(self) -> float:
        """Mean win rate across all models."""
        if not self.models:
            return 0.0
        return sum(m.rank for m in self.models) / len(self.models)

    def get_ranked_models(self) -> List[TournamentModel]:
        """Get models sorted by rank (descending)."""
        return sorted(self.models, key=lambda m: m.rank, reverse=True)


async def run_generation(
    models: List[TournamentModel],
    generation_num: int,
    games_per_match: int = 3,
) -> GenerationResult:
    """
    Run a complete generation (round-robin tournament).

    All models play against all others in round-robin format.
    10 matches run in parallel per round, then notebooks update.

    Args:
        models: List of models for this generation
        generation_num: Generation number
        games_per_match: Games per match (default 3)

    Returns:
        GenerationResult with all results
    """
    n_models = len(models)
    scheduler = RoundRobinScheduler(n_models)

    all_matches: List[MatchResult] = []
    all_games: List[GameRecord] = []

    logger.info(
        f"Generation {generation_num}: {n_models} models, "
        f"{scheduler.n_rounds} rounds, {scheduler.total_games} games"
    )
    logger.info(f"Models: {[m.model_id for m in models]}")

    for round_num, pairings in enumerate(scheduler):
        logger.debug(f"Round {round_num + 1}/{scheduler.n_rounds}")

        # Play all matches in this round in parallel
        match_tasks = []
        for pairing in pairings:
            match_id = f"G{generation_num:02d}R{round_num + 1:02d}_{pairing.player1_idx + 1:02d}v{pairing.player2_idx + 1:02d}"
            model1 = models[pairing.player1_idx]
            model2 = models[pairing.player2_idx]

            task = play_match(model1, model2, match_id, games_per_match)
            match_tasks.append(task)

        # Wait for all matches in this round to complete
        round_results = await asyncio.gather(*match_tasks)

        # Record results
        for match_result in round_results:
            all_matches.append(match_result)
            all_games.extend(match_result.games)

            # Update model stats
            model1 = next(m for m in models if m.model_id == match_result.model1_id)
            model2 = next(m for m in models if m.model_id == match_result.model2_id)

            for game in match_result.games:
                if game.result == game.result.DRAW:
                    model1.stats.record_result(won=False, draw=True)
                    model2.stats.record_result(won=False, draw=True)
                elif game.winner_id == model1.model_id:
                    model1.stats.record_result(won=True)
                    model2.stats.record_result(won=False)
                else:
                    model1.stats.record_result(won=False)
                    model2.stats.record_result(won=True)

    return GenerationResult(
        generation_num=generation_num,
        models=models,
        matches=all_matches,
        all_games=all_games,
    )
