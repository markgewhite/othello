"""Tests for round-robin scheduler."""

import pytest
from collections import Counter

from src.tournament.scheduler import (
    Pairing,
    RoundRobinScheduler,
    generate_round_robin_schedule,
    get_color_assignment,
)


class TestPairing:
    """Tests for Pairing dataclass."""

    def test_pairing_creation(self):
        p = Pairing(0, 1)
        assert p.player1_idx == 0
        assert p.player2_idx == 1

    def test_pairing_unpacking(self):
        p = Pairing(3, 5)
        p1, p2 = p
        assert p1 == 3
        assert p2 == 5


class TestGenerateSchedule:
    """Tests for schedule generation."""

    def test_basic_schedule(self):
        schedule = generate_round_robin_schedule(4)
        assert len(schedule) == 3  # n-1 rounds

    def test_20_players(self):
        schedule = generate_round_robin_schedule(20)
        assert len(schedule) == 19  # 19 rounds
        for round_pairings in schedule:
            assert len(round_pairings) == 10  # 10 matches per round

    def test_all_pairs_covered(self):
        """Verify every player plays every other player exactly once."""
        n = 20
        schedule = generate_round_robin_schedule(n)

        # Collect all pairs
        all_pairs = set()
        for round_pairings in schedule:
            for pairing in round_pairings:
                pair = tuple(sorted([pairing.player1_idx, pairing.player2_idx]))
                all_pairs.add(pair)

        # Should have n*(n-1)/2 unique pairs
        expected_pairs = n * (n - 1) // 2
        assert len(all_pairs) == expected_pairs

        # Verify each pair
        for i in range(n):
            for j in range(i + 1, n):
                assert (i, j) in all_pairs

    def test_no_player_plays_twice_per_round(self):
        """Verify each player appears exactly once per round."""
        n = 20
        schedule = generate_round_robin_schedule(n)

        for round_num, round_pairings in enumerate(schedule):
            players_in_round = []
            for pairing in round_pairings:
                players_in_round.append(pairing.player1_idx)
                players_in_round.append(pairing.player2_idx)

            # Each player should appear exactly once
            assert len(players_in_round) == n
            assert len(set(players_in_round)) == n

    def test_odd_players_raises(self):
        with pytest.raises(ValueError, match="must be even"):
            generate_round_robin_schedule(5)

    def test_minimum_players(self):
        schedule = generate_round_robin_schedule(2)
        assert len(schedule) == 1
        assert len(schedule[0]) == 1

    def test_too_few_players_raises(self):
        with pytest.raises(ValueError, match="at least 2"):
            generate_round_robin_schedule(1)


class TestRoundRobinScheduler:
    """Tests for RoundRobinScheduler class."""

    def test_scheduler_properties(self):
        scheduler = RoundRobinScheduler(20)
        assert scheduler.n_players == 20
        assert scheduler.n_rounds == 19
        assert scheduler.pairings_per_round == 10
        assert scheduler.total_matches == 190
        assert scheduler.total_games == 570

    def test_get_round(self):
        scheduler = RoundRobinScheduler(20)
        round0 = scheduler.get_round(0)
        assert len(round0) == 10

    def test_get_round_invalid(self):
        scheduler = RoundRobinScheduler(20)
        with pytest.raises(ValueError):
            scheduler.get_round(-1)
        with pytest.raises(ValueError):
            scheduler.get_round(19)

    def test_iteration(self):
        scheduler = RoundRobinScheduler(20)
        rounds = list(scheduler)
        assert len(rounds) == 19

    def test_length(self):
        scheduler = RoundRobinScheduler(20)
        assert len(scheduler) == 19


class TestColorAssignment:
    """Tests for color assignment."""

    def test_game_0_assignment(self):
        p1_color, p2_color = get_color_assignment(0)
        assert p1_color == "black"
        assert p2_color == "white"

    def test_game_1_assignment(self):
        p1_color, p2_color = get_color_assignment(1)
        assert p1_color == "white"
        assert p2_color == "black"

    def test_game_2_random(self):
        # Run multiple times to verify randomness
        results = []
        for _ in range(100):
            p1_color, p2_color = get_color_assignment(2)
            assert p1_color in ("black", "white")
            assert p2_color in ("black", "white")
            assert p1_color != p2_color
            results.append(p1_color)

        # Should have some of each (probabilistic, but very unlikely to fail)
        assert "black" in results
        assert "white" in results
