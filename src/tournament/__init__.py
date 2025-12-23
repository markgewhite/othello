"""Tournament orchestration."""

from .scheduler import (
    Pairing,
    RoundRobinScheduler,
    generate_round_robin_schedule,
    get_color_assignment,
)
from .match import (
    GameRecord,
    MatchResult,
    play_game,
    play_match,
)
from .generation import (
    ModelStats,
    TournamentModel,
    GenerationResult,
    format_model_id,
    create_initial_population,
    select_survivors,
    reproduce_population,
    run_generation,
)
from .tournament import (
    TournamentConfig,
    Tournament,
    run_baseline_evaluation,
    evaluate_model_vs_vanilla,
)

__all__ = [
    # Scheduler
    "Pairing",
    "RoundRobinScheduler",
    "generate_round_robin_schedule",
    "get_color_assignment",
    # Match
    "GameRecord",
    "MatchResult",
    "play_game",
    "play_match",
    # Generation
    "ModelStats",
    "TournamentModel",
    "GenerationResult",
    "format_model_id",
    "create_initial_population",
    "select_survivors",
    "reproduce_population",
    "run_generation",
    # Tournament
    "TournamentConfig",
    "Tournament",
    "run_baseline_evaluation",
    "evaluate_model_vs_vanilla",
]
