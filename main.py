#!/usr/bin/env python3
"""
Othello Notebook Learning Tournament

An evolutionary RL system where LLM agents learn Othello by maintaining
strategic notebooks that evolve through tournament play.
"""

from __future__ import annotations

import argparse
import asyncio
import logging
import sys
from pathlib import Path

from dotenv import load_dotenv

# Load environment variables
load_dotenv()

from src.config import load_config
from src.models.base import configure_rate_limit
from src.models.registry import list_models
from src.output.excel import create_tournament_workbook, save_workbook
from src.output.json_export import export_full_tournament, load_json
from src.tournament.tournament import (
    Tournament,
    TournamentConfig,
    run_baseline_evaluation,
    evaluate_model_vs_vanilla,
)


def setup_logging(verbose: bool = False, log_file: str = "logs/tournament.log") -> None:
    """Configure logging to console and file."""
    level = logging.DEBUG if verbose else logging.INFO
    log_format = "%(asctime)s [%(levelname)s] %(message)s"
    date_format = "%H:%M:%S"

    # Create logs directory if needed
    log_path = Path(log_file)
    log_path.parent.mkdir(parents=True, exist_ok=True)

    # Configure root logger
    root_logger = logging.getLogger()
    root_logger.setLevel(level)

    # Clear any existing handlers
    root_logger.handlers.clear()

    # Console handler
    console_handler = logging.StreamHandler()
    console_handler.setLevel(level)
    console_handler.setFormatter(logging.Formatter(log_format, date_format))
    root_logger.addHandler(console_handler)

    # File handler (with full timestamps)
    file_handler = logging.FileHandler(log_file, mode="a", encoding="utf-8")
    file_handler.setLevel(logging.DEBUG)  # Always capture DEBUG to file
    file_handler.setFormatter(
        logging.Formatter("%(asctime)s [%(levelname)s] %(name)s: %(message)s")
    )
    root_logger.addHandler(file_handler)

    # Suppress noisy HTTP request logs (only show at DEBUG)
    logging.getLogger("httpx").setLevel(logging.WARNING)
    logging.getLogger("httpcore").setLevel(logging.WARNING)

    # If verbose, allow HTTP logs at DEBUG
    if verbose:
        logging.getLogger("httpx").setLevel(logging.DEBUG)
        logging.getLogger("httpcore").setLevel(logging.DEBUG)

    logging.info(f"Logging to {log_file}")


async def cmd_run(args: argparse.Namespace) -> int:
    """Run a full tournament."""
    config = load_config(args.config)

    # Override config with command line args
    if args.generations:
        config.max_generations = args.generations
    if args.models:
        config.models_per_generation = args.models

    # Configure rate limiting for API calls
    configure_rate_limit(config.max_concurrent_requests)
    logging.info(f"Rate limit: max {config.max_concurrent_requests} concurrent requests")

    logging.info(f"Starting tournament with {config.max_generations} generations")

    # Run baseline evaluation first
    if not args.skip_baseline:
        baseline = await run_baseline_evaluation(config)
        logging.info(f"Baseline win rate: {baseline['model1_win_rate']:.1%}")
    else:
        baseline = None

    # Run tournament
    tournament = Tournament(config)
    results = await tournament.run()

    if not results:
        logging.error("Tournament produced no results")
        return 1

    # Evaluate top model vs vanilla
    if not args.skip_evaluation:
        top_model = results[-1].top_model
        evaluation = await evaluate_model_vs_vanilla(top_model, config)
        logging.info(f"Top model win rate vs vanilla: {evaluation['win_rate']:.1%}")
    else:
        evaluation = None

    # Generate outputs
    output_dir = Path(config.output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)

    # Excel workbook
    wb = create_tournament_workbook(results, evaluation, baseline)
    workbook_path = output_dir / "tournament.xlsx"
    save_workbook(wb, workbook_path)
    logging.info(f"Saved workbook to {workbook_path}")

    # JSON exports (including evaluation with vanilla strategies if enabled)
    export_paths = export_full_tournament(
        results, config, tournament.tournament_id, output_dir,
        evaluation=evaluation, baseline=baseline
    )
    for name, path in export_paths.items():
        logging.info(f"Saved {name} to {path}")

    logging.info("Tournament complete!")
    return 0


async def cmd_resume(args: argparse.Namespace) -> int:
    """Resume a tournament from checkpoint."""
    checkpoint_path = Path(args.checkpoint)
    if not checkpoint_path.exists():
        logging.error(f"Checkpoint not found: {checkpoint_path}")
        return 1

    checkpoint = load_json(checkpoint_path)
    logging.info(f"Resuming from generation {checkpoint['generation']}")

    # TODO: Implement full resume logic
    # This would need to reconstruct the models and continue from the checkpoint
    logging.warning("Resume not fully implemented yet")
    return 1


async def cmd_evaluate(args: argparse.Namespace) -> int:
    """Evaluate a specific model against vanilla."""
    config = load_config(args.config)

    # Configure rate limiting for API calls
    configure_rate_limit(config.max_concurrent_requests)

    # Load notebooks
    notebooks_path = Path(args.notebooks)
    if not notebooks_path.exists():
        logging.error(f"Notebooks file not found: {notebooks_path}")
        return 1

    notebooks = load_json(notebooks_path)

    # Find the model
    model_id = args.model
    model_data = None

    for gen_data in notebooks.get("generations", {}).values():
        if model_id in gen_data:
            model_data = gen_data[model_id]
            break

    if not model_data:
        logging.error(f"Model {model_id} not found in notebooks")
        return 1

    # Create model instance
    from src.tournament.generation import TournamentModel, format_model_id
    from src.models.registry import create_provider
    from src.notebook.notebook import Notebook

    # Parse model ID to get generation
    gen = int(model_id.split("G")[1])

    provider = create_provider(
        provider=config.provider,
        model=config.model_name,
        temperature=config.temperature,
        max_tokens=config.max_response_tokens,
        timeout_seconds=config.timeout_seconds,
    )

    notebook = Notebook(
        content=model_data.get("notebook_content", ""),
        token_budget=config.notebook_token_budget,
    )

    model = TournamentModel(
        model_id=model_id,
        provider=provider,
        notebook=notebook,
        generation=gen,
    )

    # Run evaluation
    evaluation = await evaluate_model_vs_vanilla(model, config)

    print(f"\nEvaluation Results for {model_id}:")
    print(f"  Games played: {evaluation['total_games']}")
    print(f"  Wins: {evaluation['model_wins']}")
    print(f"  Losses: {evaluation['vanilla_wins']}")
    print(f"  Draws: {evaluation['draws']}")
    print(f"  Win rate: {evaluation['win_rate']:.1%}")

    return 0


async def cmd_export_games(args: argparse.Namespace) -> int:
    """Export games for replay viewer."""
    notebooks_path = Path(args.notebooks)
    if not notebooks_path.exists():
        logging.error(f"Notebooks file not found: {notebooks_path}")
        return 1

    # For now, just copy the games.json if it exists
    output_path = Path(args.output)
    games_path = notebooks_path.parent / "games.json"

    if games_path.exists():
        import shutil
        shutil.copy(games_path, output_path)
        logging.info(f"Copied games to {output_path}")
    else:
        logging.error("games.json not found. Run a tournament first.")
        return 1

    return 0


def cmd_list_models(args: argparse.Namespace) -> int:
    """List available models."""
    models = list_models(args.provider)

    if args.provider:
        print(f"Available models for {args.provider}:")
        for model in models:
            print(f"  - {model}")
    else:
        print("Available models by provider:")
        for provider, model_list in models.items():
            print(f"\n{provider}:")
            for model in model_list:
                print(f"  - {model}")

    return 0


def main() -> int:
    """Main entry point."""
    parser = argparse.ArgumentParser(
        description="Othello Notebook Learning Tournament",
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    parser.add_argument("-v", "--verbose", action="store_true", help="Verbose output")

    subparsers = parser.add_subparsers(dest="command", help="Commands")

    # Run command
    run_parser = subparsers.add_parser("run", help="Run a full tournament")
    run_parser.add_argument(
        "-c", "--config", default="config.yaml", help="Config file path"
    )
    run_parser.add_argument(
        "-g", "--generations", type=int, help="Override max generations"
    )
    run_parser.add_argument(
        "-m", "--models", type=int, help="Override models per generation"
    )
    run_parser.add_argument(
        "--skip-baseline", action="store_true", help="Skip baseline evaluation"
    )
    run_parser.add_argument(
        "--skip-evaluation", action="store_true", help="Skip post-tournament evaluation"
    )

    # Resume command
    resume_parser = subparsers.add_parser("resume", help="Resume from checkpoint")
    resume_parser.add_argument("checkpoint", help="Checkpoint file path")
    resume_parser.add_argument(
        "-c", "--config", default="config.yaml", help="Config file path"
    )

    # Evaluate command
    eval_parser = subparsers.add_parser("evaluate", help="Evaluate model vs vanilla")
    eval_parser.add_argument("model", help="Model ID (e.g., M03G50)")
    eval_parser.add_argument(
        "-n", "--notebooks", default="results/notebooks.json",
        help="Notebooks JSON file"
    )
    eval_parser.add_argument(
        "-c", "--config", default="config.yaml", help="Config file path"
    )

    # Export games command
    export_parser = subparsers.add_parser("export-games", help="Export games for replay")
    export_parser.add_argument(
        "-n", "--notebooks", default="results/notebooks.json",
        help="Notebooks JSON file"
    )
    export_parser.add_argument(
        "-o", "--output", default="replay/games.json", help="Output file path"
    )

    # List models command
    list_parser = subparsers.add_parser("list-models", help="List available models")
    list_parser.add_argument(
        "-p", "--provider", help="Filter by provider (openai, anthropic, google)"
    )

    args = parser.parse_args()
    setup_logging(args.verbose)

    if args.command is None:
        parser.print_help()
        return 0

    if args.command == "list-models":
        return cmd_list_models(args)

    # Async commands
    if args.command == "run":
        return asyncio.run(cmd_run(args))
    elif args.command == "resume":
        return asyncio.run(cmd_resume(args))
    elif args.command == "evaluate":
        return asyncio.run(cmd_evaluate(args))
    elif args.command == "export-games":
        return asyncio.run(cmd_export_games(args))

    return 0


if __name__ == "__main__":
    sys.exit(main())
