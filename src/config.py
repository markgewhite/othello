"""Configuration loading and validation."""

from __future__ import annotations

from pathlib import Path
from typing import Any, Dict

import yaml

from src.tournament.tournament import TournamentConfig


def load_config(path: str | Path) -> TournamentConfig:
    """
    Load tournament configuration from YAML file.

    Args:
        path: Path to config.yaml file

    Returns:
        TournamentConfig instance
    """
    path = Path(path)
    if not path.exists():
        raise FileNotFoundError(f"Config file not found: {path}")

    with open(path) as f:
        data = yaml.safe_load(f)

    return parse_config(data)


def parse_config(data: Dict[str, Any]) -> TournamentConfig:
    """
    Parse configuration dictionary into TournamentConfig.

    Args:
        data: Configuration dictionary from YAML

    Returns:
        TournamentConfig instance
    """
    tournament = data.get("tournament", {})
    notebook = data.get("notebook", {})
    model = data.get("model", {})
    evaluation = data.get("evaluation", {})
    output = data.get("output", {})

    return TournamentConfig(
        # Tournament settings
        max_generations=tournament.get("generations", 50),
        models_per_generation=tournament.get("models_per_generation", 20),
        games_per_match=tournament.get("games_per_pairing", 3),
        survivors_per_generation=tournament.get("survivors", 10),
        checkpoint_frequency=tournament.get("checkpoint_frequency", 5),
        early_stopping_similarity=tournament.get("early_stopping_similarity", 0.9),

        # Notebook settings
        notebook_token_budget=notebook.get("token_budget", 500),

        # Model settings
        provider=model.get("provider", "openai"),
        model_name=model.get("model_name", "gpt-4o-mini"),
        temperature=model.get("temperature", 0.7),
        max_response_tokens=model.get("max_response_tokens", 150),
        timeout_seconds=model.get("timeout_seconds", 30.0),
        max_concurrent_requests=model.get("max_concurrent_requests", 5),

        # Evaluation settings
        games_vs_vanilla=evaluation.get("games_vs_vanilla", 9),
        baseline_games=evaluation.get("baseline_games", 9),
        vanilla_self_strategy=evaluation.get("vanilla_self_strategy", False),

        # Output settings
        output_dir=output.get("workbook_path", "results").rsplit("/", 1)[0]
        if "/" in output.get("workbook_path", "results") else "results",
        checkpoint_dir=output.get("checkpoint_path", "checkpoints").rstrip("/"),
    )


def save_config(config: TournamentConfig, path: str | Path) -> None:
    """
    Save configuration to YAML file.

    Args:
        config: TournamentConfig instance
        path: Output path
    """
    data = {
        "tournament": {
            "generations": config.max_generations,
            "models_per_generation": config.models_per_generation,
            "games_per_pairing": config.games_per_match,
            "survivors": config.survivors_per_generation,
            "checkpoint_frequency": config.checkpoint_frequency,
            "early_stopping_similarity": config.early_stopping_similarity,
        },
        "notebook": {
            "token_budget": config.notebook_token_budget,
        },
        "model": {
            "provider": config.provider,
            "model_name": config.model_name,
            "temperature": config.temperature,
            "max_response_tokens": config.max_response_tokens,
            "timeout_seconds": config.timeout_seconds,
            "max_concurrent_requests": config.max_concurrent_requests,
        },
        "evaluation": {
            "games_vs_vanilla": config.games_vs_vanilla,
            "baseline_games": config.baseline_games,
            "vanilla_self_strategy": config.vanilla_self_strategy,
        },
        "output": {
            "workbook_path": f"{config.output_dir}/tournament.xlsx",
            "notebook_json_path": f"{config.output_dir}/notebooks.json",
            "games_json_path": f"{config.output_dir}/games.json",
            "checkpoint_path": config.checkpoint_dir,
        },
    }

    path = Path(path)
    with open(path, "w") as f:
        yaml.dump(data, f, default_flow_style=False, sort_keys=False)
