"""Tests for Othello game state machine."""

import pytest

from src.game.othello import OthelloGame, Color, GameResult, Move
from src.game.board import Board, Square


class TestGameInitialization:
    """Tests for game setup."""

    def test_black_starts(self):
        game = OthelloGame()
        assert game.current_player == Color.BLACK

    def test_empty_move_history(self):
        game = OthelloGame()
        assert len(game.move_history) == 0

    def test_not_game_over_at_start(self):
        game = OthelloGame()
        assert not game.is_game_over


class TestColorEnum:
    """Tests for Color enum."""

    def test_color_square_conversion(self):
        assert Color.BLACK.square == Square.BLACK
        assert Color.WHITE.square == Square.WHITE

    def test_color_opponent(self):
        assert Color.BLACK.opponent == Color.WHITE
        assert Color.WHITE.opponent == Color.BLACK

    def test_color_symbol(self):
        assert Color.BLACK.symbol == "X"
        assert Color.WHITE.symbol == "O"


class TestLegalMoves:
    """Tests for getting legal moves."""

    def test_black_starting_legal_moves(self):
        game = OthelloGame()
        moves = game.get_legal_moves()
        # Black can play D3, C4, F5, E6
        expected = ["D3", "C4", "F5", "E6"]
        assert sorted(moves) == sorted(expected)

    def test_white_moves_after_black(self):
        game = OthelloGame()
        game.make_move("D3")
        assert game.current_player == Color.WHITE

        moves = game.get_legal_moves()
        assert len(moves) > 0


class TestMakingMoves:
    """Tests for making moves."""

    def test_valid_move_switches_player(self):
        game = OthelloGame()
        game.make_move("D3")
        assert game.current_player == Color.WHITE

    def test_valid_move_recorded(self):
        game = OthelloGame()
        game.make_move("D3")
        assert len(game.move_history) == 1
        assert game.move_history[0].position == "D3"
        assert game.move_history[0].color == Color.BLACK

    def test_illegal_move_raises(self):
        game = OthelloGame()
        with pytest.raises(ValueError, match="Illegal move"):
            game.make_move("A1")

    def test_move_updates_board(self):
        game = OthelloGame()
        old_score = game.get_score()
        game.make_move("D3")
        new_score = game.get_score()
        # Black should have gained pieces
        assert new_score[0] > old_score[0]

    def test_multiple_moves(self):
        game = OthelloGame()
        game.make_move("D3")
        game.make_move("C3")
        game.make_move("C4")

        assert len(game.move_history) == 3
        assert game.move_count == 3


class TestPassing:
    """Tests for pass handling."""

    def test_cannot_pass_with_legal_moves(self):
        game = OthelloGame()
        # Black has legal moves at start
        result = game.pass_turn()
        assert not result
        assert game.current_player == Color.BLACK  # Still Black's turn

    def test_must_pass_detection(self):
        game = OthelloGame()
        # At start, no one must pass
        assert not game.must_pass()


class TestGameEnd:
    """Tests for game end conditions."""

    def test_game_not_over_during_play(self):
        game = OthelloGame()
        game.make_move("D3")
        assert not game.is_game_over

    def test_result_none_during_play(self):
        game = OthelloGame()
        assert game.get_result() is None


class TestScoring:
    """Tests for score calculation."""

    def test_starting_score(self):
        game = OthelloGame()
        black, white = game.get_score()
        assert black == 2
        assert white == 2

    def test_score_after_move(self):
        game = OthelloGame()
        game.make_move("D3")  # Black flips D4
        black, white = game.get_score()
        assert black == 4  # 2 original + 1 new + 1 flipped
        assert white == 1  # 2 original - 1 flipped


class TestMoveHistory:
    """Tests for move history tracking."""

    def test_move_history_string_single(self):
        game = OthelloGame()
        game.make_move("D3")
        assert game.get_move_history_string() == "D3"

    def test_move_history_string_multiple(self):
        game = OthelloGame()
        game.make_move("D3")
        game.make_move("C3")
        game.make_move("C4")
        assert game.get_move_history_string() == "D3,C3,C4"

    def test_last_move(self):
        game = OthelloGame()
        assert game.get_last_move() is None

        game.make_move("D3")
        last = game.get_last_move()
        assert last is not None
        assert last.position == "D3"
        assert last.color == Color.BLACK


class TestMove:
    """Tests for Move dataclass."""

    def test_move_string(self):
        move = Move(Color.BLACK, "D3")
        assert str(move) == "black: D3"

    def test_pass_string(self):
        move = Move(Color.WHITE, "", was_pass=True)
        assert str(move) == "white: pass"


class TestGameString:
    """Tests for game string representation."""

    def test_game_string_shows_board(self):
        game = OthelloGame()
        s = str(game)
        assert "A B C D E F G H" in s

    def test_game_string_shows_score(self):
        game = OthelloGame()
        s = str(game)
        assert "Score:" in s

    def test_game_string_shows_current_player(self):
        game = OthelloGame()
        s = str(game)
        assert "To play: Black" in s


class TestCompleteGame:
    """Integration test for a sequence of moves."""

    def test_opening_sequence(self):
        """Test a common opening sequence."""
        game = OthelloGame()

        # Play a few moves
        moves = ["D3", "C5", "D6", "E3"]
        for move in moves:
            assert move in game.get_legal_moves()
            game.make_move(move)

        assert game.move_count == 4
        assert not game.is_game_over
        black, white = game.get_score()
        assert black + white > 4  # More pieces on board
