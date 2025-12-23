"""Othello board representation and logic."""

from __future__ import annotations

from enum import IntEnum
from typing import Iterator

import numpy as np


class Square(IntEnum):
    """Square state values."""

    EMPTY = 0
    BLACK = 1
    WHITE = 2


# Direction vectors for checking flips (row_delta, col_delta)
DIRECTIONS = [
    (-1, -1), (-1, 0), (-1, 1),
    (0, -1),           (0, 1),
    (1, -1),  (1, 0),  (1, 1),
]


class Board:
    """
    Othello board representation.

    Uses numpy array internally with 0=empty, 1=black, 2=white.
    Coordinates use chess-style notation: columns A-H, rows 1-8.
    """

    def __init__(self, grid: np.ndarray | None = None) -> None:
        """
        Initialize board.

        Args:
            grid: Optional 8x8 numpy array. If None, creates starting position.
        """
        if grid is not None:
            if grid.shape != (8, 8):
                raise ValueError("Grid must be 8x8")
            self._grid = grid.copy()
        else:
            self._grid = self._starting_position()

    @staticmethod
    def _starting_position() -> np.ndarray:
        """Create the standard Othello starting position."""
        grid = np.zeros((8, 8), dtype=np.int8)
        # D4, E5 = White; D5, E4 = Black
        # Using 0-indexed: row 3-4, col 3-4
        grid[3, 3] = Square.WHITE  # D4
        grid[3, 4] = Square.BLACK  # E4
        grid[4, 3] = Square.BLACK  # D5
        grid[4, 4] = Square.WHITE  # E5
        return grid

    def copy(self) -> Board:
        """Return a copy of this board."""
        return Board(self._grid)

    @staticmethod
    def parse_position(pos: str) -> tuple[int, int]:
        """
        Parse algebraic notation to (row, col) indices.

        Args:
            pos: Position like "D3" or "d3"

        Returns:
            Tuple of (row, col) as 0-indexed integers.

        Raises:
            ValueError: If position is invalid.
        """
        pos = pos.strip().upper()
        if len(pos) < 2:
            raise ValueError(f"Invalid position: {pos}")

        col_char = pos[0]
        row_str = pos[1:]

        if col_char < 'A' or col_char > 'H':
            raise ValueError(f"Invalid column: {col_char}")

        try:
            row_num = int(row_str)
        except ValueError:
            raise ValueError(f"Invalid row: {row_str}")

        if row_num < 1 or row_num > 8:
            raise ValueError(f"Invalid row number: {row_num}")

        col = ord(col_char) - ord('A')
        row = row_num - 1

        return (row, col)

    @staticmethod
    def format_position(row: int, col: int) -> str:
        """
        Convert (row, col) indices to algebraic notation.

        Args:
            row: 0-indexed row (0-7)
            col: 0-indexed column (0-7)

        Returns:
            Position string like "D3".
        """
        col_char = chr(ord('A') + col)
        row_num = row + 1
        return f"{col_char}{row_num}"

    def get(self, row: int, col: int) -> Square:
        """Get the square value at (row, col)."""
        return Square(self._grid[row, col])

    def _get_flips(self, row: int, col: int, color: Square) -> list[tuple[int, int]]:
        """
        Get all positions that would be flipped by placing color at (row, col).

        Returns empty list if move is invalid.
        """
        if self._grid[row, col] != Square.EMPTY:
            return []

        opponent = Square.WHITE if color == Square.BLACK else Square.BLACK
        all_flips = []

        for dr, dc in DIRECTIONS:
            flips = []
            r, c = row + dr, col + dc

            # Walk in this direction, collecting opponent pieces
            while 0 <= r < 8 and 0 <= c < 8 and self._grid[r, c] == opponent:
                flips.append((r, c))
                r += dr
                c += dc

            # Check if we ended on our own piece (valid bracket)
            if flips and 0 <= r < 8 and 0 <= c < 8 and self._grid[r, c] == color:
                all_flips.extend(flips)

        return all_flips

    def is_legal_move(self, row: int, col: int, color: Square) -> bool:
        """Check if placing color at (row, col) is a legal move."""
        return len(self._get_flips(row, col, color)) > 0

    def get_legal_moves(self, color: Square) -> list[tuple[int, int]]:
        """
        Get all legal moves for the given color.

        Returns:
            List of (row, col) tuples representing legal moves.
        """
        moves = []
        for row in range(8):
            for col in range(8):
                if self.is_legal_move(row, col, color):
                    moves.append((row, col))
        return moves

    def apply_move(self, row: int, col: int, color: Square) -> Board:
        """
        Apply a move and return a new board with the result.

        Args:
            row: Row index (0-7)
            col: Column index (0-7)
            color: The color placing a disc

        Returns:
            New Board with the move applied.

        Raises:
            ValueError: If the move is illegal.
        """
        flips = self._get_flips(row, col, color)
        if not flips:
            raise ValueError(
                f"Illegal move: {self.format_position(row, col)} for "
                f"{'Black' if color == Square.BLACK else 'White'}"
            )

        new_grid = self._grid.copy()
        new_grid[row, col] = color
        for r, c in flips:
            new_grid[r, c] = color

        return Board(new_grid)

    def get_score(self) -> tuple[int, int]:
        """
        Get the current score.

        Returns:
            Tuple of (black_count, white_count).
        """
        black = int(np.sum(self._grid == Square.BLACK))
        white = int(np.sum(self._grid == Square.WHITE))
        return (black, white)

    def has_legal_moves(self, color: Square) -> bool:
        """Check if the given color has any legal moves."""
        for row in range(8):
            for col in range(8):
                if self.is_legal_move(row, col, color):
                    return True
        return False

    def is_game_over(self) -> bool:
        """Check if the game is over (neither player can move)."""
        return (
            not self.has_legal_moves(Square.BLACK) and
            not self.has_legal_moves(Square.WHITE)
        )

    def __str__(self) -> str:
        """
        Return text representation for LLM consumption.

        Format:
          A B C D E F G H
        1 . . . . . . . .
        2 . . . . . . . .
        ...
        """
        symbols = {Square.EMPTY: '.', Square.BLACK: 'X', Square.WHITE: 'O'}
        lines = ['  A B C D E F G H']

        for row in range(8):
            row_chars = [symbols[Square(self._grid[row, col])] for col in range(8)]
            lines.append(f"{row + 1} {' '.join(row_chars)}")

        return '\n'.join(lines)

    def __eq__(self, other: object) -> bool:
        """Check equality with another board."""
        if not isinstance(other, Board):
            return NotImplemented
        return np.array_equal(self._grid, other._grid)

    def __hash__(self) -> int:
        """Hash based on grid state."""
        return hash(self._grid.tobytes())

    @property
    def grid(self) -> np.ndarray:
        """Return a copy of the internal grid."""
        return self._grid.copy()
