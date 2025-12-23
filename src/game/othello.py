"""Othello game state machine."""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum

from .board import Board, Square


class Color(Enum):
    """Player colors."""

    BLACK = "black"
    WHITE = "white"

    @property
    def square(self) -> Square:
        """Convert to Square enum for board operations."""
        return Square.BLACK if self == Color.BLACK else Square.WHITE

    @property
    def opponent(self) -> Color:
        """Get the opponent color."""
        return Color.WHITE if self == Color.BLACK else Color.BLACK

    @property
    def symbol(self) -> str:
        """Get the board symbol for this color."""
        return "X" if self == Color.BLACK else "O"


class GameResult(Enum):
    """Game outcome."""

    BLACK_WINS = "B"
    WHITE_WINS = "W"
    DRAW = "D"


@dataclass
class Move:
    """A single move in the game."""

    color: Color
    position: str  # Algebraic notation, e.g., "D3"
    was_pass: bool = False

    def __str__(self) -> str:
        if self.was_pass:
            return f"{self.color.value}: pass"
        return f"{self.color.value}: {self.position}"


@dataclass
class OthelloGame:
    """
    Othello game state machine.

    Tracks board state, current player, move history, and determines game outcome.
    """

    board: Board = field(default_factory=Board)
    current_player: Color = Color.BLACK
    move_history: list[Move] = field(default_factory=list)
    _game_over: bool = False
    _consecutive_passes: int = 0

    def get_legal_moves(self) -> list[str]:
        """
        Get legal moves for the current player in algebraic notation.

        Returns:
            List of position strings like ["D3", "C4", ...].
            Empty list if player must pass.
        """
        moves = self.board.get_legal_moves(self.current_player.square)
        return [Board.format_position(r, c) for r, c in moves]

    def make_move(self, position: str) -> bool:
        """
        Make a move for the current player.

        Args:
            position: Move in algebraic notation (e.g., "D3")

        Returns:
            True if move was successful, False if game is over.

        Raises:
            ValueError: If the move is illegal.
        """
        if self._game_over:
            return False

        row, col = Board.parse_position(position)

        if not self.board.is_legal_move(row, col, self.current_player.square):
            raise ValueError(f"Illegal move: {position}")

        self.board = self.board.apply_move(row, col, self.current_player.square)
        self.move_history.append(Move(self.current_player, position))
        self._consecutive_passes = 0

        self._advance_turn()
        return True

    def pass_turn(self) -> bool:
        """
        Pass the current player's turn (when no legal moves available).

        Returns:
            True if pass was valid, False if game is over or player has legal moves.
        """
        if self._game_over:
            return False

        if self.board.has_legal_moves(self.current_player.square):
            return False

        self.move_history.append(Move(self.current_player, "", was_pass=True))
        self._consecutive_passes += 1

        if self._consecutive_passes >= 2:
            self._game_over = True
        else:
            self._advance_turn()

        return True

    def _advance_turn(self) -> None:
        """Advance to the next player's turn, handling forced passes."""
        self.current_player = self.current_player.opponent

        # Check if next player must pass
        if not self.board.has_legal_moves(self.current_player.square):
            if not self.board.has_legal_moves(self.current_player.opponent.square):
                # Neither player can move - game over
                self._game_over = True

    @property
    def is_game_over(self) -> bool:
        """Check if the game has ended."""
        return self._game_over or self.board.is_game_over()

    def get_score(self) -> tuple[int, int]:
        """
        Get current score.

        Returns:
            Tuple of (black_score, white_score).
        """
        return self.board.get_score()

    def get_result(self) -> GameResult | None:
        """
        Get the game result.

        Returns:
            GameResult if game is over, None if game is still in progress.
        """
        if not self.is_game_over:
            return None

        black, white = self.get_score()
        if black > white:
            return GameResult.BLACK_WINS
        elif white > black:
            return GameResult.WHITE_WINS
        else:
            return GameResult.DRAW

    def get_winner(self) -> Color | None:
        """
        Get the winning color.

        Returns:
            Color of winner, or None if draw or game not over.
        """
        result = self.get_result()
        if result == GameResult.BLACK_WINS:
            return Color.BLACK
        elif result == GameResult.WHITE_WINS:
            return Color.WHITE
        return None

    def get_move_history_string(self) -> str:
        """
        Get move history as a comma-separated string.

        Format: "D3,C3,C4,..." (passes shown as "pass")
        """
        moves = []
        for move in self.move_history:
            if move.was_pass:
                moves.append("pass")
            else:
                moves.append(move.position)
        return ",".join(moves)

    def get_last_move(self) -> Move | None:
        """Get the most recent move, or None if no moves made."""
        return self.move_history[-1] if self.move_history else None

    def must_pass(self) -> bool:
        """Check if current player must pass (no legal moves)."""
        return not self.board.has_legal_moves(self.current_player.square)

    @property
    def move_count(self) -> int:
        """Get the number of moves made (excluding passes)."""
        return sum(1 for m in self.move_history if not m.was_pass)

    def __str__(self) -> str:
        """Return string representation showing board and status."""
        lines = [str(self.board)]
        black, white = self.get_score()
        lines.append(f"\nScore: Black {black} - White {white}")
        if self.is_game_over:
            result = self.get_result()
            if result == GameResult.DRAW:
                lines.append("Result: Draw")
            else:
                winner = "Black" if result == GameResult.BLACK_WINS else "White"
                lines.append(f"Result: {winner} wins")
        else:
            lines.append(f"To play: {self.current_player.value.capitalize()}")
        return "\n".join(lines)
