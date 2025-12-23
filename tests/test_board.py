"""Tests for Othello board logic."""

import pytest
import numpy as np

from src.game.board import Board, Square


class TestPositionParsing:
    """Tests for position parsing and formatting."""

    def test_parse_valid_positions(self):
        assert Board.parse_position("A1") == (0, 0)
        assert Board.parse_position("H8") == (7, 7)
        assert Board.parse_position("D3") == (2, 3)
        assert Board.parse_position("E4") == (3, 4)

    def test_parse_lowercase(self):
        assert Board.parse_position("a1") == (0, 0)
        assert Board.parse_position("d3") == (2, 3)

    def test_parse_with_whitespace(self):
        assert Board.parse_position("  D3  ") == (2, 3)

    def test_parse_invalid_column(self):
        with pytest.raises(ValueError, match="Invalid column"):
            Board.parse_position("I1")
        with pytest.raises(ValueError, match="Invalid column"):
            Board.parse_position("Z5")

    def test_parse_invalid_row(self):
        with pytest.raises(ValueError, match="Invalid row"):
            Board.parse_position("A0")
        with pytest.raises(ValueError, match="Invalid row"):
            Board.parse_position("A9")

    def test_parse_too_short(self):
        with pytest.raises(ValueError, match="Invalid position"):
            Board.parse_position("A")

    def test_format_position(self):
        assert Board.format_position(0, 0) == "A1"
        assert Board.format_position(7, 7) == "H8"
        assert Board.format_position(2, 3) == "D3"


class TestStartingPosition:
    """Tests for the initial board setup."""

    def test_starting_position_center_pieces(self):
        board = Board()
        # D4 = White, E4 = Black (row 3)
        # D5 = Black, E5 = White (row 4)
        assert board.get(3, 3) == Square.WHITE  # D4
        assert board.get(3, 4) == Square.BLACK  # E4
        assert board.get(4, 3) == Square.BLACK  # D5
        assert board.get(4, 4) == Square.WHITE  # E5

    def test_starting_position_score(self):
        board = Board()
        black, white = board.get_score()
        assert black == 2
        assert white == 2

    def test_corners_empty(self):
        board = Board()
        assert board.get(0, 0) == Square.EMPTY  # A1
        assert board.get(0, 7) == Square.EMPTY  # H1
        assert board.get(7, 0) == Square.EMPTY  # A8
        assert board.get(7, 7) == Square.EMPTY  # H8


class TestLegalMoves:
    """Tests for legal move detection."""

    def test_black_starting_moves(self):
        board = Board()
        moves = board.get_legal_moves(Square.BLACK)
        # Black can play D3, C4, F5, E6
        expected = [(2, 3), (3, 2), (4, 5), (5, 4)]
        assert sorted(moves) == sorted(expected)

    def test_white_starting_moves(self):
        board = Board()
        moves = board.get_legal_moves(Square.WHITE)
        # White can play E3, F4, C5, D6
        expected = [(2, 4), (3, 5), (4, 2), (5, 3)]
        assert sorted(moves) == sorted(expected)

    def test_no_legal_moves_on_occupied(self):
        board = Board()
        # Center squares are occupied
        assert not board.is_legal_move(3, 3, Square.BLACK)
        assert not board.is_legal_move(3, 4, Square.WHITE)

    def test_no_legal_moves_without_bracket(self):
        board = Board()
        # A1 doesn't bracket anything
        assert not board.is_legal_move(0, 0, Square.BLACK)
        assert not board.is_legal_move(0, 0, Square.WHITE)


class TestMoveApplication:
    """Tests for applying moves and flipping."""

    def test_first_move_flip(self):
        board = Board()
        # Black plays D3, should flip D4 (White -> Black)
        new_board = board.apply_move(2, 3, Square.BLACK)

        assert new_board.get(2, 3) == Square.BLACK  # New piece
        assert new_board.get(3, 3) == Square.BLACK  # Flipped from White

    def test_original_board_unchanged(self):
        board = Board()
        original_score = board.get_score()
        _ = board.apply_move(2, 3, Square.BLACK)

        # Original board should be unchanged
        assert board.get_score() == original_score
        assert board.get(3, 3) == Square.WHITE

    def test_illegal_move_raises(self):
        board = Board()
        with pytest.raises(ValueError, match="Illegal move"):
            board.apply_move(0, 0, Square.BLACK)

    def test_multiple_direction_flip(self):
        # Set up a board where a move flips in multiple directions
        grid = np.zeros((8, 8), dtype=np.int8)
        grid[3, 3] = Square.BLACK
        grid[3, 4] = Square.WHITE
        grid[3, 5] = Square.WHITE
        grid[4, 4] = Square.WHITE
        grid[5, 5] = Square.WHITE
        board = Board(grid)

        # Black at F4 should flip E4 (horizontal) and potentially diagonal
        new_board = board.apply_move(3, 6, Square.BLACK)
        assert new_board.get(3, 4) == Square.BLACK  # Flipped
        assert new_board.get(3, 5) == Square.BLACK  # Flipped


class TestGameOver:
    """Tests for game end detection."""

    def test_starting_position_not_over(self):
        board = Board()
        assert not board.is_game_over()

    def test_full_board_game_over(self):
        # All black board
        grid = np.full((8, 8), Square.BLACK, dtype=np.int8)
        board = Board(grid)
        assert board.is_game_over()

    def test_has_legal_moves_starting(self):
        board = Board()
        assert board.has_legal_moves(Square.BLACK)
        assert board.has_legal_moves(Square.WHITE)


class TestStringRepresentation:
    """Tests for board string formatting."""

    def test_starting_position_string(self):
        board = Board()
        s = str(board)

        # Should have header row
        assert "A B C D E F G H" in s

        # Should have row numbers
        assert "1 " in s
        assert "8 " in s

        # Should show center pieces
        lines = s.split('\n')
        # Row 4 (index 4 in output) should have X and O
        row4 = lines[4]  # "4 . . . X O . . ."
        assert 'X' in row4
        assert 'O' in row4

    def test_board_dimensions(self):
        board = Board()
        s = str(board)
        lines = s.split('\n')
        assert len(lines) == 9  # Header + 8 rows


class TestBoardEquality:
    """Tests for board comparison."""

    def test_equal_boards(self):
        board1 = Board()
        board2 = Board()
        assert board1 == board2

    def test_different_boards(self):
        board1 = Board()
        board2 = board1.apply_move(2, 3, Square.BLACK)
        assert board1 != board2

    def test_copy_equals_original(self):
        board = Board()
        copy = board.copy()
        assert board == copy
        assert board is not copy
