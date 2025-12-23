"""Match orchestration - playing games between two models."""

from __future__ import annotations

import asyncio
import logging
import random
from dataclasses import dataclass, field
from typing import TYPE_CHECKING, List, Tuple

from src.game.othello import OthelloGame, Color, GameResult
from src.models.base import parse_move
from src.prompts.templates import (
    format_game_system_prompt,
    format_first_turn_prompt,
    format_turn_prompt,
    format_notebook_update_prompt,
)

if TYPE_CHECKING:
    from src.tournament.generation import TournamentModel

logger = logging.getLogger(__name__)


@dataclass
class GameRecord:
    """Record of a single game."""

    game_id: str
    black_model_id: str
    white_model_id: str
    result: GameResult
    black_score: int
    white_score: int
    moves: List[str]
    move_count: int

    @property
    def winner_id(self) -> str | None:
        """Get the winner's model ID, or None for draw."""
        if self.result == GameResult.BLACK_WINS:
            return self.black_model_id
        elif self.result == GameResult.WHITE_WINS:
            return self.white_model_id
        return None


@dataclass
class MatchResult:
    """Result of a match (3 games) between two models."""

    model1_id: str
    model2_id: str
    games: List[GameRecord] = field(default_factory=list)

    @property
    def model1_wins(self) -> int:
        """Games won by model 1."""
        return sum(1 for g in self.games if g.winner_id == self.model1_id)

    @property
    def model2_wins(self) -> int:
        """Games won by model 2."""
        return sum(1 for g in self.games if g.winner_id == self.model2_id)

    @property
    def draws(self) -> int:
        """Number of draws."""
        return sum(1 for g in self.games if g.result == GameResult.DRAW)


async def play_game(
    black_model: "TournamentModel",
    white_model: "TournamentModel",
    game_id: str,
) -> GameRecord:
    """
    Play a single game of Othello between two models.

    Args:
        black_model: Model playing as Black
        white_model: Model playing as White
        game_id: Unique identifier for this game

    Returns:
        GameRecord with the game results
    """
    game = OthelloGame()
    models = {Color.BLACK: black_model, Color.WHITE: white_model}

    # Build system prompts for each player
    system_prompts = {
        Color.BLACK: format_game_system_prompt(Color.BLACK, black_model.notebook.content),
        Color.WHITE: format_game_system_prompt(Color.WHITE, white_model.notebook.content),
    }

    move_list: List[str] = []
    is_first_move = {Color.BLACK: True, Color.WHITE: True}

    while not game.is_game_over:
        current_color = game.current_player
        current_model = models[current_color]
        legal_moves = game.get_legal_moves()

        if not legal_moves:
            # Must pass
            game.pass_turn()
            continue

        # Build turn prompt
        if is_first_move[current_color]:
            turn_prompt = format_first_turn_prompt(
                str(game.board),
                legal_moves,
            )
            is_first_move[current_color] = False
        else:
            last_move = game.get_last_move()
            last_move_str = last_move.position if last_move and not last_move.was_pass else "pass"
            turn_prompt = format_turn_prompt(
                str(game.board),
                legal_moves,
                current_color.opponent.symbol,
                last_move_str,
            )

        # Get move from model
        move = await get_model_move(
            current_model,
            system_prompts[current_color],
            turn_prompt,
            legal_moves,
        )

        # Make the move
        game.make_move(move)
        move_list.append(move)

    # Game over - get results
    result = game.get_result()
    black_score, white_score = game.get_score()

    return GameRecord(
        game_id=game_id,
        black_model_id=black_model.model_id,
        white_model_id=white_model.model_id,
        result=result,
        black_score=black_score,
        white_score=white_score,
        moves=move_list,
        move_count=len(move_list),
    )


async def get_model_move(
    model: "TournamentModel",
    system_prompt: str,
    turn_prompt: str,
    legal_moves: List[str],
    max_retries: int = 1,
) -> str:
    """
    Get a move from a model with retry logic.

    Args:
        model: The TournamentModel to get a move from
        system_prompt: System prompt for the model
        turn_prompt: Turn-specific prompt
        legal_moves: List of legal moves
        max_retries: Number of retries on invalid move

    Returns:
        A valid move from legal_moves
    """
    for attempt in range(max_retries + 1):
        try:
            response = await model.provider.get_move(system_prompt, turn_prompt)
            move = parse_move(response, legal_moves)

            if move is not None:
                return move

            # Invalid move - retry with feedback
            if attempt < max_retries:
                logger.debug(
                    f"Model {model.model_id} gave invalid move '{response}', retrying"
                )
                turn_prompt = (
                    f"Your response '{response}' was not a valid move. "
                    f"Legal moves are: {', '.join(legal_moves)}. "
                    f"Please respond with only a valid move (e.g., '{legal_moves[0]}')."
                )

        except Exception as e:
            logger.warning(f"Error getting move from {model.model_id}: {e}")
            if attempt < max_retries:
                await asyncio.sleep(1)  # Brief delay before retry
                continue

    # All retries failed - pick random legal move
    move = random.choice(legal_moves)
    logger.info(f"Model {model.model_id} failed to provide valid move, using random: {move}")
    return move


async def update_model_notebook(
    model: "TournamentModel",
    color: Color,
    result: GameResult,
    your_score: int,
    opponent_score: int,
    move_history: str,
) -> None:
    """
    Update a model's notebook after a game.

    Args:
        model: The TournamentModel to update
        color: Color the model played as
        result: Game result
        your_score: Model's final score
        opponent_score: Opponent's final score
        move_history: Comma-separated move history
    """
    prompt = format_notebook_update_prompt(
        color=color,
        result=result,
        your_score=your_score,
        opponent_score=opponent_score,
        move_history=move_history,
        notebook_content=model.notebook.content,
        token_budget=model.notebook.token_budget,
    )

    try:
        new_content = await model.provider.update_notebook(prompt)
        model.notebook.update(new_content)
        logger.debug(f"Updated notebook for {model.model_id}")
    except Exception as e:
        logger.warning(f"Failed to update notebook for {model.model_id}: {e}")


async def play_match(
    model1: "TournamentModel",
    model2: "TournamentModel",
    match_id: str,
    games_per_match: int = 3,
) -> MatchResult:
    """
    Play a match (multiple games) between two models.

    Color assignment:
    - Game 0: Random
    - Games 1 to n-1: Alternate from game 0
    - If odd number of games, last game is random

    After each game, both models update their notebooks.

    Args:
        model1: First model
        model2: Second model
        match_id: Unique match identifier
        games_per_match: Number of games per match (default 3)

    Returns:
        MatchResult with all game records
    """
    result = MatchResult(model1_id=model1.model_id, model2_id=model2.model_id)

    # Randomly decide who plays Black in game 0
    model1_plays_black_first = random.random() < 0.5
    is_odd_games = games_per_match % 2 == 1

    for game_num in range(games_per_match):
        # Determine color assignment
        is_last_game = game_num == games_per_match - 1

        if is_last_game and is_odd_games:
            # Last game with odd count: random
            if random.random() < 0.5:
                black_model, white_model = model1, model2
            else:
                black_model, white_model = model2, model1
        else:
            # Alternate based on game 0's random assignment
            model1_plays_black = (game_num % 2 == 0) == model1_plays_black_first
            if model1_plays_black:
                black_model, white_model = model1, model2
            else:
                black_model, white_model = model2, model1

        game_id = f"{match_id}_G{game_num + 1}"

        # Play the game
        game_record = await play_game(black_model, white_model, game_id)
        result.games.append(game_record)

        # Log game outcome
        if game_record.result == GameResult.DRAW:
            outcome = "Draw"
        elif game_record.result == GameResult.BLACK_WINS:
            outcome = f"{black_model.model_id} wins"
        else:
            outcome = f"{white_model.model_id} wins"
        logger.info(
            f"  Game {game_num + 1}: {black_model.model_id} (B) vs {white_model.model_id} (W) - "
            f"{outcome} ({game_record.black_score}-{game_record.white_score})"
        )

        # Update notebooks for both players (in parallel)
        move_history = ",".join(game_record.moves)

        await asyncio.gather(
            update_model_notebook(
                black_model,
                Color.BLACK,
                game_record.result,
                game_record.black_score,
                game_record.white_score,
                move_history,
            ),
            update_model_notebook(
                white_model,
                Color.WHITE,
                game_record.result,
                game_record.white_score,
                game_record.black_score,
                move_history,
            ),
        )

    # Log match outcome
    logger.info(
        f"Match {match_id}: {model1.model_id} {result.model1_wins}-{result.model2_wins} "
        f"{model2.model_id} ({result.draws} draws)"
    )

    return result
