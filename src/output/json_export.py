"""JSON export for tournament data."""

from __future__ import annotations

import json
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, TYPE_CHECKING

if TYPE_CHECKING:
    from src.tournament.generation import GenerationResult, TournamentModel
    from src.tournament.match import GameRecord
    from src.tournament.tournament import TournamentConfig


def export_notebooks(
    results: List["GenerationResult"],
    config: "TournamentConfig",
    tournament_id: str,
) -> Dict[str, Any]:
    """
    Export all notebooks as JSON.

    Args:
        results: List of generation results
        config: Tournament configuration
        tournament_id: Unique tournament identifier

    Returns:
        Dict structure for JSON serialization
    """
    data = {
        "tournament_id": tournament_id,
        "timestamp": datetime.now().isoformat(),
        "config": {
            "notebook_budget": config.notebook_token_budget,
            "generations": config.max_generations,
            "models_per_generation": config.models_per_generation,
            "provider": config.provider,
            "model_name": config.model_name,
        },
        "generations": {},
    }

    for gen_result in results:
        gen_key = str(gen_result.generation_num)
        data["generations"][gen_key] = {}

        for model in gen_result.models:
            data["generations"][gen_key][model.model_id] = {
                "parent": model.parent_id,
                "ancestor": model.ancestor_id,
                "notebook_content": model.notebook.content,
                "notebook_token_count": model.notebook.token_count,
                "wins": model.stats.wins,
                "draws": model.stats.draws,
                "losses": model.stats.losses,
                "win_rate": model.stats.win_rate,
                "rank": gen_result.get_ranked_models().index(model) + 1
                if model in gen_result.get_ranked_models() else None,
                "survived": model in gen_result.get_ranked_models()[:10]
                if len(gen_result.get_ranked_models()) >= 10 else True,
            }

    return data


def export_games(
    results: List["GenerationResult"],
    tournament_id: str,
) -> List[Dict[str, Any]]:
    """
    Export all games as JSON array for replay viewer.

    Args:
        results: List of generation results
        tournament_id: Unique tournament identifier

    Returns:
        List of game records
    """
    games = []

    for gen_result in results:
        for game in gen_result.all_games:
            games.append({
                "tournament_id": tournament_id,
                "game_id": game.game_id,
                "generation": gen_result.generation_num,
                "black": game.black_model_id,
                "white": game.white_model_id,
                "result": game.result.value,
                "black_score": game.black_score,
                "white_score": game.white_score,
                "move_count": game.move_count,
                "moves": game.moves,
            })

    return games


def save_json(data: Any, path: str | Path) -> None:
    """
    Save data to JSON file.

    Args:
        data: Data to serialize
        path: Output file path
    """
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)

    with open(path, "w") as f:
        json.dump(data, f, indent=2)


def load_json(path: str | Path) -> Any:
    """
    Load data from JSON file.

    Args:
        path: Input file path

    Returns:
        Parsed JSON data
    """
    with open(path) as f:
        return json.load(f)


def export_evaluation(
    evaluation: Dict[str, Any],
    baseline: Dict[str, Any] | None,
    tournament_id: str,
    config: "TournamentConfig",
) -> Dict[str, Any]:
    """
    Export evaluation results as JSON.

    Args:
        evaluation: Evaluation results (model vs vanilla)
        baseline: Baseline results (vanilla vs vanilla), or None
        tournament_id: Unique tournament identifier
        config: Tournament configuration

    Returns:
        Dict structure for JSON serialization
    """
    data = {
        "tournament_id": tournament_id,
        "timestamp": datetime.now().isoformat(),
        "config": {
            "games_vs_vanilla": config.games_vs_vanilla,
            "vanilla_self_strategy": config.vanilla_self_strategy,
            "notebook_token_budget": config.notebook_token_budget,
        },
        "evaluation": evaluation,
    }

    if baseline:
        data["baseline"] = baseline

    return data


def export_full_tournament(
    results: List["GenerationResult"],
    config: "TournamentConfig",
    tournament_id: str,
    output_dir: str | Path,
    evaluation: Dict[str, Any] | None = None,
    baseline: Dict[str, Any] | None = None,
) -> Dict[str, Path]:
    """
    Export all tournament data (notebooks, games, and evaluation).

    Args:
        results: List of generation results
        config: Tournament configuration
        tournament_id: Unique tournament identifier
        output_dir: Output directory
        evaluation: Optional evaluation results (model vs vanilla)
        baseline: Optional baseline results (vanilla vs vanilla)

    Returns:
        Dict mapping export type to file path
    """
    output_dir = Path(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)

    paths = {}

    # Export notebooks
    notebooks_path = output_dir / "notebooks.json"
    notebooks_data = export_notebooks(results, config, tournament_id)
    save_json(notebooks_data, notebooks_path)
    paths["notebooks"] = notebooks_path

    # Export games
    games_path = output_dir / "games.json"
    games_data = export_games(results, tournament_id)
    save_json(games_data, games_path)
    paths["games"] = games_path

    # Export evaluation (if provided)
    if evaluation is not None:
        eval_path = output_dir / "evaluation.json"
        eval_data = export_evaluation(evaluation, baseline, tournament_id, config)
        save_json(eval_data, eval_path)
        paths["evaluation"] = eval_path

    return paths
