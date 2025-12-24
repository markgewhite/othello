"""Main tournament orchestration."""

from __future__ import annotations

import asyncio
import json
import logging
from dataclasses import dataclass, field, asdict
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Optional
from uuid import uuid4

from src.notebook.similarity import mean_pairwise_similarity
from src.tournament.generation import (
    TournamentModel,
    GenerationResult,
    create_initial_population,
    select_survivors,
    reproduce_population,
    run_generation,
)

logger = logging.getLogger(__name__)


@dataclass
class TournamentConfig:
    """Configuration for a tournament."""

    # Tournament parameters
    max_generations: int = 50
    models_per_generation: int = 20
    games_per_match: int = 3
    survivors_per_generation: int = 10
    checkpoint_frequency: int = 5
    early_stopping_similarity: float = 0.9

    # Notebook settings
    notebook_token_budget: int = 500

    # Model settings
    provider: str = "openai"
    model_name: str = "gpt-4o-mini"
    temperature: float = 0.7
    max_response_tokens: int = 150
    timeout_seconds: float = 30.0

    # Evaluation settings
    games_vs_vanilla: int = 9
    baseline_games: int = 9
    vanilla_self_strategy: bool = False  # If True, vanilla generates its own strategy

    # Rate limiting
    max_concurrent_requests: int = 5

    # Output paths
    output_dir: str = "results"
    checkpoint_dir: str = "checkpoints"


@dataclass
class TournamentState:
    """State of a tournament that can be checkpointed."""

    tournament_id: str
    config: TournamentConfig
    current_generation: int
    generation_results: List[GenerationResult] = field(default_factory=list)
    start_time: str = field(default_factory=lambda: datetime.now().isoformat())

    @property
    def is_complete(self) -> bool:
        """Check if tournament has completed all generations."""
        return self.current_generation >= self.config.max_generations


class Tournament:
    """
    Main tournament controller.

    Manages the multi-generational tournament, checkpointing, and evaluation.
    """

    def __init__(self, config: TournamentConfig):
        self.config = config
        self.tournament_id = str(uuid4())[:8]
        self.generation_results: List[GenerationResult] = []
        self.current_models: List[TournamentModel] = []
        self._stopped = False

    async def run(self) -> List[GenerationResult]:
        """
        Run the complete tournament.

        Returns:
            List of GenerationResult for each generation
        """
        logger.info(f"Starting tournament {self.tournament_id}")
        logger.info(f"Config: {self.config.max_generations} generations, "
                    f"{self.config.models_per_generation} models")

        # Create initial population
        self.current_models = create_initial_population(
            n_models=self.config.models_per_generation,
            generation=1,
            provider_name=self.config.provider,
            model_name=self.config.model_name,
            temperature=self.config.temperature,
            max_tokens=self.config.max_response_tokens,
            timeout_seconds=self.config.timeout_seconds,
            notebook_budget=self.config.notebook_token_budget,
        )
        logger.info(f"Created initial population: {[m.model_id for m in self.current_models]}")

        for gen_num in range(1, self.config.max_generations + 1):
            if self._stopped:
                logger.info("Tournament stopped")
                break

            logger.info(f"=== Generation {gen_num} ===")

            # Run generation
            result = await run_generation(
                models=self.current_models,
                generation_num=gen_num,
                games_per_match=self.config.games_per_match,
            )
            self.generation_results.append(result)

            # Log results
            top = result.top_model
            logger.info(
                f"Top model: {top.model_id} with {top.stats.win_rate:.1%} win rate"
            )

            # Check for early stopping
            if self._check_convergence(result):
                logger.info("Early stopping: notebooks have converged")
                break

            # Checkpoint
            if gen_num % self.config.checkpoint_frequency == 0:
                await self._save_checkpoint(gen_num)

            # Selection and reproduction for next generation
            if gen_num < self.config.max_generations:
                # Select top half of population (or configured amount, whichever is smaller)
                n_survivors = min(
                    self.config.survivors_per_generation,
                    len(result.models) // 2,
                )
                n_survivors = max(n_survivors, 1)  # At least 1 survivor

                survivors = select_survivors(
                    result.models,
                    n_survivors,
                )
                logger.info(
                    f"Selected {len(survivors)} survivors: "
                    f"{[m.model_id for m in survivors]}"
                )

                self.current_models = reproduce_population(
                    survivors,
                    self.config.models_per_generation,
                    gen_num + 1,
                )

        logger.info(f"Tournament complete: {len(self.generation_results)} generations")
        return self.generation_results

    def _check_convergence(self, result: GenerationResult) -> bool:
        """
        Check if notebooks have converged (early stopping condition).

        Args:
            result: Current generation result

        Returns:
            True if mean pairwise similarity exceeds threshold
        """
        # Get top 10 notebooks
        ranked = result.get_ranked_models()[:10]
        notebook_contents = [m.notebook.content for m in ranked]

        # Skip empty notebooks
        non_empty = [c for c in notebook_contents if c.strip()]
        if len(non_empty) < 2:
            return False

        similarity = mean_pairwise_similarity(non_empty)
        logger.debug(f"Mean notebook similarity: {similarity:.3f}")

        return similarity >= self.config.early_stopping_similarity

    async def _save_checkpoint(self, generation: int) -> None:
        """Save a checkpoint of the current state."""
        checkpoint_dir = Path(self.config.checkpoint_dir)
        checkpoint_dir.mkdir(parents=True, exist_ok=True)

        checkpoint_path = checkpoint_dir / f"gen_{generation:02d}.json"

        checkpoint_data = {
            "tournament_id": self.tournament_id,
            "generation": generation,
            "timestamp": datetime.now().isoformat(),
            "models": [
                {
                    "model_id": m.model_id,
                    "notebook_content": m.notebook.content,
                    "parent_id": m.parent_id,
                    "ancestor_id": m.ancestor_id,
                    "stats": {
                        "wins": m.stats.wins,
                        "losses": m.stats.losses,
                        "draws": m.stats.draws,
                    },
                }
                for m in self.current_models
            ],
        }

        with open(checkpoint_path, "w") as f:
            json.dump(checkpoint_data, f, indent=2)

        logger.info(f"Saved checkpoint to {checkpoint_path}")

    def stop(self) -> None:
        """Signal the tournament to stop after current generation."""
        self._stopped = True


async def run_baseline_evaluation(
    config: TournamentConfig,
) -> Dict[str, Any]:
    """
    Run baseline evaluation: vanilla vs vanilla.

    If vanilla_self_strategy is enabled, both vanilla models generate fresh
    ad-hoc strategies before each game. This establishes the variance when
    two models with arbitrary strategies play each other.

    Args:
        config: Tournament configuration

    Returns:
        Dict with baseline statistics and strategies (if generated)
    """
    from src.tournament.match import play_game
    from src.game.othello import GameResult
    import random

    if config.vanilla_self_strategy:
        logger.info("Running baseline evaluation (ad-hoc strategy vs ad-hoc strategy)")
    else:
        logger.info("Running baseline evaluation (vanilla vs vanilla)")

    # Create two vanilla models
    notebook_budget = config.notebook_token_budget if config.vanilla_self_strategy else 0

    model1 = create_initial_population(
        n_models=1,
        generation=0,
        provider_name=config.provider,
        model_name=config.model_name,
        temperature=config.temperature,
        max_tokens=config.max_response_tokens,
        timeout_seconds=config.timeout_seconds,
        notebook_budget=notebook_budget,
    )[0]
    model1.model_id = "Vanilla1"

    model2 = create_initial_population(
        n_models=1,
        generation=0,
        provider_name=config.provider,
        model_name=config.model_name,
        temperature=config.temperature,
        max_tokens=config.max_response_tokens,
        timeout_seconds=config.timeout_seconds,
        notebook_budget=notebook_budget,
    )[0]
    model2.model_id = "Vanilla2"

    # Track results and strategies
    total_wins_1 = 0
    total_wins_2 = 0
    total_draws = 0
    strategies: List[Dict[str, Any]] = []

    n_games = config.baseline_games

    for game_num in range(n_games):
        # Generate fresh strategies for both models before each game
        if config.vanilla_self_strategy:
            game_strategies = {"game": game_num + 1}
            for model, key in [(model1, "vanilla1"), (model2, "vanilla2")]:
                try:
                    strategy = await _generate_vanilla_strategy(
                        model.provider, config.notebook_token_budget
                    )
                    model.notebook.update(strategy)
                    game_strategies[key] = {
                        "strategy": strategy,
                        "token_count": model.notebook.token_count,
                    }
                except Exception as e:
                    logger.warning(f"Failed to generate strategy for {model.model_id}: {e}")
                    game_strategies[key] = {"strategy": None, "error": str(e)}
            strategies.append(game_strategies)
            logger.info(f"Game {game_num + 1}: Generated strategies for both vanilla models")

        # Alternate colors
        if game_num % 2 == 0:
            black_model, white_model = model1, model2
        else:
            black_model, white_model = model2, model1

        # Random for last game if odd total
        if game_num == n_games - 1 and n_games % 2 == 1:
            if random.random() < 0.5:
                black_model, white_model = model1, model2
            else:
                black_model, white_model = model2, model1

        game_id = f"baseline_G{game_num + 1}"
        game_record = await play_game(black_model, white_model, game_id)

        # Record result
        if game_record.result == GameResult.DRAW:
            outcome = "Draw"
            total_draws += 1
        elif game_record.winner_id == model1.model_id:
            outcome = f"{model1.model_id} wins"
            total_wins_1 += 1
        else:
            outcome = f"{model2.model_id} wins"
            total_wins_2 += 1

        logger.info(
            f"  Game {game_num + 1}: {black_model.model_id} (B) vs "
            f"{white_model.model_id} (W) - {outcome} "
            f"({game_record.black_score}-{game_record.white_score})"
        )

    total = total_wins_1 + total_wins_2 + total_draws
    logger.info(
        f"Baseline: {total} games, "
        f"M1 wins {total_wins_1}, M2 wins {total_wins_2}, draws {total_draws}"
    )

    result = {
        "total_games": total,
        "model1_wins": total_wins_1,
        "model2_wins": total_wins_2,
        "draws": total_draws,
        "model1_win_rate": (total_wins_1 + 0.5 * total_draws) / total if total > 0 else 0,
        "vanilla_self_strategy": config.vanilla_self_strategy,
    }

    if config.vanilla_self_strategy and strategies:
        result["strategies"] = strategies

    return result


async def _generate_vanilla_strategy(
    provider,
    token_budget: int,
) -> str:
    """Generate a fresh ad-hoc strategy for vanilla model."""
    from src.prompts.templates import format_strategy_generation_prompt

    prompt = format_strategy_generation_prompt(token_budget)
    strategy = await provider.update_notebook(prompt, max_tokens=token_budget + 100)
    return strategy


async def evaluate_model_vs_vanilla(
    model: TournamentModel,
    config: TournamentConfig,
) -> Dict[str, Any]:
    """
    Evaluate a trained model against a vanilla (no notebook) model.

    If vanilla_self_strategy is enabled, the vanilla model generates a fresh
    ad-hoc strategy before EACH game (same token budget as evolved notebooks).
    This tests whether the evolved strategy beats arbitrary strategies, not
    just a model with no strategy at all.

    Args:
        model: Trained model to evaluate
        config: Tournament configuration

    Returns:
        Dict with evaluation statistics and vanilla strategies (if generated)
    """
    from src.tournament.match import play_game, update_model_notebook
    from src.game.othello import Color, GameResult
    import random

    logger.info(f"Evaluating {model.model_id} vs vanilla")

    # Create vanilla opponent
    notebook_budget = config.notebook_token_budget if config.vanilla_self_strategy else 0

    vanilla = create_initial_population(
        n_models=1,
        generation=0,
        provider_name=config.provider,
        model_name=config.model_name,
        temperature=config.temperature,
        max_tokens=config.max_response_tokens,
        timeout_seconds=config.timeout_seconds,
        notebook_budget=notebook_budget,
    )[0]
    vanilla.model_id = "Vanilla"

    # Track results and strategies
    model_wins = 0
    vanilla_wins = 0
    draws = 0
    vanilla_strategies: List[Dict[str, Any]] = []
    game_records = []

    n_games = config.games_vs_vanilla

    for game_num in range(n_games):
        # Generate fresh strategy for vanilla before each game
        if config.vanilla_self_strategy:
            try:
                strategy = await _generate_vanilla_strategy(
                    vanilla.provider, config.notebook_token_budget
                )
                vanilla.notebook.update(strategy)
                vanilla_strategies.append({
                    "game": game_num + 1,
                    "strategy": strategy,
                    "token_count": vanilla.notebook.token_count,
                })
                logger.info(
                    f"Game {game_num + 1}: Vanilla strategy generated "
                    f"({vanilla.notebook.token_count} tokens)"
                )
            except Exception as e:
                logger.warning(f"Failed to generate vanilla strategy: {e}")
                vanilla_strategies.append({
                    "game": game_num + 1,
                    "strategy": None,
                    "error": str(e),
                })

        # Alternate colors, with random for odd games
        if game_num % 2 == 0:
            black_model, white_model = model, vanilla
        else:
            black_model, white_model = vanilla, model

        # Random assignment for last game if odd total
        if game_num == n_games - 1 and n_games % 2 == 1:
            if random.random() < 0.5:
                black_model, white_model = model, vanilla
            else:
                black_model, white_model = vanilla, model

        game_id = f"eval_G{game_num + 1}"
        game_record = await play_game(black_model, white_model, game_id)
        game_records.append(game_record)

        # Log result
        if game_record.result == GameResult.DRAW:
            outcome = "Draw"
            draws += 1
        elif game_record.winner_id == model.model_id:
            outcome = f"{model.model_id} wins"
            model_wins += 1
        else:
            outcome = "Vanilla wins"
            vanilla_wins += 1

        logger.info(
            f"  Game {game_num + 1}: {black_model.model_id} (B) vs "
            f"{white_model.model_id} (W) - {outcome} "
            f"({game_record.black_score}-{game_record.white_score})"
        )

        # Update trained model's notebook (it learns), but not vanilla
        move_history = ",".join(game_record.moves)
        model_color = Color.BLACK if black_model == model else Color.WHITE
        model_score = game_record.black_score if model_color == Color.BLACK else game_record.white_score
        opp_score = game_record.white_score if model_color == Color.BLACK else game_record.black_score

        await update_model_notebook(
            model, model_color, game_record.result,
            model_score, opp_score, move_history
        )

    total = model_wins + vanilla_wins + draws
    win_rate = (model_wins + 0.5 * draws) / total if total > 0 else 0

    logger.info(
        f"Evaluation: {total} games, "
        f"{model.model_id} wins {model_wins}, vanilla wins {vanilla_wins}, draws {draws}"
    )

    result = {
        "model_id": model.model_id,
        "total_games": total,
        "model_wins": model_wins,
        "vanilla_wins": vanilla_wins,
        "draws": draws,
        "win_rate": win_rate,
    }

    # Include vanilla strategies if self-strategy was enabled
    if config.vanilla_self_strategy and vanilla_strategies:
        result["vanilla_strategies"] = vanilla_strategies

    return result
