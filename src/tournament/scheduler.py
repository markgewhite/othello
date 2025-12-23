"""Round-robin tournament scheduling."""

from __future__ import annotations

import random
from dataclasses import dataclass
from typing import List, Tuple, TypeVar

T = TypeVar("T")


@dataclass
class Pairing:
    """A pairing of two players for a match."""

    player1_idx: int
    player2_idx: int

    def __iter__(self):
        """Allow unpacking as (p1, p2)."""
        yield self.player1_idx
        yield self.player2_idx


def generate_round_robin_schedule(n_players: int) -> List[List[Pairing]]:
    """
    Generate a round-robin schedule using the circle method.

    For n players:
    - If n is odd, add a "bye" player (n+1 players)
    - Results in n-1 rounds (or n rounds if bye added)
    - Each round has n/2 pairings

    Args:
        n_players: Number of players (must be >= 2)

    Returns:
        List of rounds, where each round is a list of Pairings
    """
    if n_players < 2:
        raise ValueError("Need at least 2 players")

    # If odd number of players, we'd need a bye - but for our tournament
    # we always have 20 players (even)
    if n_players % 2 != 0:
        raise ValueError("Number of players must be even")

    # Circle method: fix player 0, rotate others
    # Players 1 to n-1 are arranged in a circle and rotate each round

    players = list(range(n_players))
    n_rounds = n_players - 1
    schedule = []

    for round_num in range(n_rounds):
        round_pairings = []

        # Pair player 0 with player at top of rotation
        round_pairings.append(Pairing(players[0], players[1]))

        # Pair remaining players from outside in
        for i in range(2, n_players // 2 + 1):
            p1_idx = i
            p2_idx = n_players - i + 1
            round_pairings.append(Pairing(players[p1_idx], players[p2_idx]))

        schedule.append(round_pairings)

        # Rotate: keep player 0 fixed, rotate others
        # [0, 1, 2, 3, 4, 5] -> [0, 5, 1, 2, 3, 4]
        players = [players[0]] + [players[-1]] + players[1:-1]

    return schedule


def get_color_assignment(game_number: int) -> Tuple[str, str]:
    """
    Determine color assignment for a game within a match.

    Match consists of 3 games:
    - Game 0: Player 1 is Black, Player 2 is White
    - Game 1: Player 1 is White, Player 2 is Black
    - Game 2: Random assignment

    Args:
        game_number: 0, 1, or 2

    Returns:
        Tuple of (player1_color, player2_color) where color is "black" or "white"
    """
    if game_number == 0:
        return ("black", "white")
    elif game_number == 1:
        return ("white", "black")
    else:
        # Random for game 2
        if random.random() < 0.5:
            return ("black", "white")
        else:
            return ("white", "black")


class RoundRobinScheduler:
    """
    Scheduler for round-robin tournament.

    Generates pairings for a complete round-robin where each player
    plays every other player once (in a match of 3 games).
    """

    def __init__(self, n_players: int):
        """
        Initialize scheduler.

        Args:
            n_players: Number of players (must be even, >= 2)
        """
        self.n_players = n_players
        self._schedule = generate_round_robin_schedule(n_players)

    @property
    def n_rounds(self) -> int:
        """Number of rounds in the tournament."""
        return len(self._schedule)

    @property
    def pairings_per_round(self) -> int:
        """Number of pairings (matches) per round."""
        return self.n_players // 2

    @property
    def total_matches(self) -> int:
        """Total number of matches (each is 3 games)."""
        return self.n_rounds * self.pairings_per_round

    @property
    def total_games(self) -> int:
        """Total number of individual games."""
        return self.total_matches * 3

    def get_round(self, round_num: int) -> List[Pairing]:
        """
        Get pairings for a specific round.

        Args:
            round_num: Round number (0-indexed)

        Returns:
            List of Pairings for the round
        """
        if round_num < 0 or round_num >= self.n_rounds:
            raise ValueError(f"Invalid round number: {round_num}")
        return self._schedule[round_num]

    def get_all_rounds(self) -> List[List[Pairing]]:
        """Get all rounds."""
        return self._schedule

    def __iter__(self):
        """Iterate over rounds."""
        return iter(self._schedule)

    def __len__(self):
        """Number of rounds."""
        return len(self._schedule)
