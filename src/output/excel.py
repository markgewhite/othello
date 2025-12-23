"""Excel workbook generation for tournament results."""

from __future__ import annotations

from pathlib import Path
from typing import Dict, List, TYPE_CHECKING

from openpyxl import Workbook
from openpyxl.styles import Font, Alignment, PatternFill, Border, Side
from openpyxl.utils import get_column_letter

if TYPE_CHECKING:
    from src.tournament.generation import GenerationResult, TournamentModel
    from src.tournament.match import GameRecord


def create_tournament_workbook(
    results: List["GenerationResult"],
    evaluation_results: Dict | None = None,
    baseline_results: Dict | None = None,
) -> Workbook:
    """
    Create an Excel workbook with tournament results.

    Args:
        results: List of GenerationResult for each generation
        evaluation_results: Optional evaluation vs vanilla results
        baseline_results: Optional baseline (vanilla vs vanilla) results

    Returns:
        openpyxl Workbook
    """
    wb = Workbook()

    # Remove default sheet
    wb.remove(wb.active)

    # Create Summary sheet first
    _create_summary_sheet(wb, results)

    # Create sheet for each generation
    for gen_result in results:
        _create_generation_sheet(wb, gen_result)

    # Create Lineage sheet
    _create_lineage_sheet(wb, results)

    # Create Games sheet
    _create_games_sheet(wb, results)

    # Create Evaluation sheet if we have results
    if evaluation_results or baseline_results:
        _create_evaluation_sheet(wb, evaluation_results, baseline_results)

    return wb


def _create_summary_sheet(wb: Workbook, results: List["GenerationResult"]) -> None:
    """Create the Summary sheet."""
    ws = wb.create_sheet("Summary")

    # Headers
    headers = [
        "Generation", "Top Model", "Top Win%", "Mean Win%",
        "Notebook Similarity", "Surviving Lineages"
    ]
    for col, header in enumerate(headers, 1):
        cell = ws.cell(row=1, column=col, value=header)
        cell.font = Font(bold=True)
        cell.alignment = Alignment(horizontal="center")

    # Data rows
    for row_idx, gen_result in enumerate(results, 2):
        top = gen_result.top_model
        ranked = gen_result.get_ranked_models()

        # Count unique ancestors in top 10
        top_10 = ranked[:10]
        unique_ancestors = len(set(m.ancestor_id for m in top_10))

        ws.cell(row=row_idx, column=1, value=gen_result.generation_num)
        ws.cell(row=row_idx, column=2, value=top.model_id)
        ws.cell(row=row_idx, column=3, value=f"{top.stats.win_rate:.1%}")
        ws.cell(row=row_idx, column=4, value=f"{gen_result.mean_win_rate:.1%}")
        ws.cell(row=row_idx, column=5, value="")  # TODO: calculate similarity
        ws.cell(row=row_idx, column=6, value=unique_ancestors)

    # Auto-size columns
    for col in range(1, len(headers) + 1):
        ws.column_dimensions[get_column_letter(col)].width = 18


def _create_generation_sheet(wb: Workbook, gen_result: "GenerationResult") -> None:
    """Create a sheet for a single generation with head-to-head results."""
    ws = wb.create_sheet(f"Generation_{gen_result.generation_num}")

    models = gen_result.get_ranked_models()
    n_models = len(models)

    # Create model ID to index mapping
    id_to_idx = {m.model_id: i for i, m in enumerate(models)}

    # Build head-to-head matrix
    h2h: Dict[tuple, Dict[str, int]] = {}  # (model1, model2) -> {wins, draws, losses}
    for game in gen_result.all_games:
        black_id = game.black_model_id
        white_id = game.white_model_id

        for attacker, defender in [(black_id, white_id), (white_id, black_id)]:
            key = (attacker, defender)
            if key not in h2h:
                h2h[key] = {"W": 0, "D": 0, "L": 0}

            if game.winner_id == attacker:
                h2h[key]["W"] += 1
            elif game.winner_id == defender:
                h2h[key]["L"] += 1
            else:
                h2h[key]["D"] += 1

    # Headers
    header_style = Font(bold=True)

    # Top-left cell
    ws.cell(row=1, column=1, value="")

    # Column headers (model IDs)
    for col, model in enumerate(models, 2):
        cell = ws.cell(row=1, column=col, value=model.model_id)
        cell.font = header_style
        cell.alignment = Alignment(horizontal="center")

    # Summary column headers
    summary_cols = ["W", "D", "L", "Win%", "Rank"]
    for col, header in enumerate(summary_cols, n_models + 2):
        cell = ws.cell(row=1, column=col, value=header)
        cell.font = header_style
        cell.alignment = Alignment(horizontal="center")

    # Row headers and data
    for row, model in enumerate(models, 2):
        # Row header
        cell = ws.cell(row=row, column=1, value=model.model_id)
        cell.font = header_style

        # Head-to-head cells
        for col, opponent in enumerate(models, 2):
            if model.model_id == opponent.model_id:
                ws.cell(row=row, column=col, value="-")
            else:
                key = (model.model_id, opponent.model_id)
                if key in h2h:
                    record = h2h[key]
                    ws.cell(row=row, column=col, value=f"{record['W']}-{record['D']}-{record['L']}")
                else:
                    ws.cell(row=row, column=col, value="0-0-0")

        # Summary columns
        ws.cell(row=row, column=n_models + 2, value=model.stats.wins)
        ws.cell(row=row, column=n_models + 3, value=model.stats.draws)
        ws.cell(row=row, column=n_models + 4, value=model.stats.losses)
        ws.cell(row=row, column=n_models + 5, value=f"{model.stats.win_rate:.1%}")
        ws.cell(row=row, column=n_models + 6, value=row - 1)  # Rank

    # Auto-size columns
    ws.column_dimensions["A"].width = 10
    for col in range(2, n_models + len(summary_cols) + 2):
        ws.column_dimensions[get_column_letter(col)].width = 10


def _create_lineage_sheet(wb: Workbook, results: List["GenerationResult"]) -> None:
    """Create the Lineage sheet."""
    ws = wb.create_sheet("Lineage")

    headers = ["Model", "Generation", "Parent", "Ancestor"]
    for col, header in enumerate(headers, 1):
        cell = ws.cell(row=1, column=col, value=header)
        cell.font = Font(bold=True)

    row = 2
    for gen_result in results:
        for model in gen_result.models:
            ws.cell(row=row, column=1, value=model.model_id)
            ws.cell(row=row, column=2, value=model.generation)
            ws.cell(row=row, column=3, value=model.parent_id or "-")
            ws.cell(row=row, column=4, value=model.ancestor_id)
            row += 1

    for col in range(1, 5):
        ws.column_dimensions[get_column_letter(col)].width = 15


def _create_games_sheet(wb: Workbook, results: List["GenerationResult"]) -> None:
    """Create the Games sheet."""
    ws = wb.create_sheet("Games")

    headers = [
        "Game_ID", "Generation", "Black", "White", "Result",
        "Black_Score", "White_Score", "Move_Count", "Moves"
    ]
    for col, header in enumerate(headers, 1):
        cell = ws.cell(row=1, column=col, value=header)
        cell.font = Font(bold=True)

    row = 2
    for gen_result in results:
        for game in gen_result.all_games:
            ws.cell(row=row, column=1, value=game.game_id)
            ws.cell(row=row, column=2, value=gen_result.generation_num)
            ws.cell(row=row, column=3, value=game.black_model_id)
            ws.cell(row=row, column=4, value=game.white_model_id)
            ws.cell(row=row, column=5, value=game.result.value)
            ws.cell(row=row, column=6, value=game.black_score)
            ws.cell(row=row, column=7, value=game.white_score)
            ws.cell(row=row, column=8, value=game.move_count)
            ws.cell(row=row, column=9, value=",".join(game.moves))
            row += 1

    # Auto-size columns
    widths = [15, 12, 10, 10, 8, 12, 12, 12, 50]
    for col, width in enumerate(widths, 1):
        ws.column_dimensions[get_column_letter(col)].width = width


def _create_evaluation_sheet(
    wb: Workbook,
    evaluation_results: Dict | None,
    baseline_results: Dict | None,
) -> None:
    """Create the Evaluation sheet."""
    ws = wb.create_sheet("Evaluation")

    headers = [
        "Model", "vs Vanilla Wins", "vs Vanilla Losses", "vs Vanilla Draws",
        "Win%", "vs Baseline"
    ]
    for col, header in enumerate(headers, 1):
        cell = ws.cell(row=1, column=col, value=header)
        cell.font = Font(bold=True)

    row = 2

    # Baseline row
    if baseline_results:
        ws.cell(row=row, column=1, value="Baseline (Vanilla vs Vanilla)")
        ws.cell(row=row, column=2, value="-")
        ws.cell(row=row, column=3, value="-")
        ws.cell(row=row, column=4, value=baseline_results.get("draws", 0))
        baseline_wr = baseline_results.get("model1_win_rate", 0.5)
        ws.cell(row=row, column=5, value=f"{baseline_wr:.1%}")
        ws.cell(row=row, column=6, value="-")
        row += 1

    # Evaluation results
    if evaluation_results:
        ws.cell(row=row, column=1, value=evaluation_results.get("model_id", ""))
        ws.cell(row=row, column=2, value=evaluation_results.get("model_wins", 0))
        ws.cell(row=row, column=3, value=evaluation_results.get("vanilla_wins", 0))
        ws.cell(row=row, column=4, value=evaluation_results.get("draws", 0))
        win_rate = evaluation_results.get("win_rate", 0)
        ws.cell(row=row, column=5, value=f"{win_rate:.1%}")

        # vs Baseline improvement
        if baseline_results:
            baseline_wr = baseline_results.get("model1_win_rate", 0.5)
            improvement = (win_rate - 0.5) * 100  # Improvement over 50%
            ws.cell(row=row, column=6, value=f"{improvement:+.1f}%")

    for col in range(1, 7):
        ws.column_dimensions[get_column_letter(col)].width = 18


def save_workbook(wb: Workbook, path: str | Path) -> None:
    """Save workbook to file."""
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    wb.save(path)
