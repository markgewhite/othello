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


def export_full_tournament(
    results: List["GenerationResult"],
    config: "TournamentConfig",
    tournament_id: str,
    output_dir: str | Path,
) -> Dict[str, Path]:
    """
    Export all tournament data (notebooks and games).

    Args:
        results: List of generation results
        config: Tournament configuration
        tournament_id: Unique tournament identifier
        output_dir: Output directory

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

    return paths
