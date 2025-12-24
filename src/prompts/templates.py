"""Prompt templates for Othello gameplay and notebook updates."""

from __future__ import annotations

from src.game.othello import Color, GameResult


# System prompt for gameplay
GAME_SYSTEM_PROMPT = """You are playing Othello against an opponent.

Rules:
- 8x8 board
- You place a disc to bracket opponent discs horizontally, vertically, or diagonally
- Bracketed discs flip to your colour
- If you cannot make a legal move, you pass
- Game ends when neither player can move
- Most discs wins

You are playing as {colour} ({symbol}). Your opponent is {opponent_colour} ({opponent_symbol}).

Your strategic notebook:
{notebook}

Use insights from your notebook to inform your play. Each turn you will receive the current board, your legal moves, and the opponent's last move. Respond with only your move coordinates (e.g., "D3")."""


# Turn prompt for first move
FIRST_TURN_PROMPT = """Game start.

{board}

Legal moves: {legal_moves}

Your move:"""


# Turn prompt for subsequent moves
SUBSEQUENT_TURN_PROMPT = """{opponent_symbol} played: {last_move}

{board}

Legal moves: {legal_moves}

Your move:"""


# Prompt for notebook update after a game
NOTEBOOK_UPDATE_PROMPT = """You just completed an Othello game.

You played: {colour} ({symbol})
Result: {result} ({your_score}-{opponent_score})

Game moves:
{move_history}

Your current strategic notebook:
{notebook}

Update your notebook based on what you learned. Include strategies, heuristics, or principles for winning. You must rewrite the entire notebook within {token_budget} tokens.

Output only the new notebook contents."""


def format_game_system_prompt(
    color: Color,
    notebook_content: str,
) -> str:
    """
    Format the game system prompt.

    Args:
        color: The player's color
        notebook_content: Current notebook content

    Returns:
        Formatted system prompt
    """
    opponent = color.opponent
    notebook_text = notebook_content if notebook_content else "(empty - no learned strategies yet)"

    return GAME_SYSTEM_PROMPT.format(
        colour=color.value.capitalize(),
        symbol=color.symbol,
        opponent_colour=opponent.value.capitalize(),
        opponent_symbol=opponent.symbol,
        notebook=notebook_text,
    )


def format_first_turn_prompt(
    board_str: str,
    legal_moves: list[str],
) -> str:
    """
    Format the first turn prompt.

    Args:
        board_str: Board string representation
        legal_moves: List of legal moves

    Returns:
        Formatted turn prompt
    """
    return FIRST_TURN_PROMPT.format(
        board=board_str,
        legal_moves=", ".join(legal_moves),
    )


def format_turn_prompt(
    board_str: str,
    legal_moves: list[str],
    opponent_symbol: str,
    last_move: str,
) -> str:
    """
    Format a subsequent turn prompt.

    Args:
        board_str: Board string representation
        legal_moves: List of legal moves
        opponent_symbol: Opponent's symbol (X or O)
        last_move: Opponent's last move

    Returns:
        Formatted turn prompt
    """
    return SUBSEQUENT_TURN_PROMPT.format(
        opponent_symbol=opponent_symbol,
        last_move=last_move,
        board=board_str,
        legal_moves=", ".join(legal_moves),
    )


# Prompt for vanilla model to generate its own strategy
STRATEGY_GENERATION_PROMPT = """You are about to play a series of Othello games.

Rules:
- 8x8 board
- You place a disc to bracket opponent discs horizontally, vertically, or diagonally
- Bracketed discs flip to your colour
- If you cannot make a legal move, you pass
- Game ends when neither player can move
- Most discs wins

Before playing, describe your strategic approach for Othello. Include:
- Core principles and priorities
- Opening, mid-game, and end-game strategies
- Heuristics for evaluating moves
- Common patterns or tactics to employ

Write your strategy within {token_budget} tokens. Output only the strategy content."""


def format_strategy_generation_prompt(token_budget: int) -> str:
    """
    Format the strategy generation prompt for vanilla models.

    Args:
        token_budget: Token budget for the strategy (same as notebook budget)

    Returns:
        Formatted prompt
    """
    return STRATEGY_GENERATION_PROMPT.format(token_budget=token_budget)


def format_notebook_update_prompt(
    color: Color,
    result: GameResult,
    your_score: int,
    opponent_score: int,
    move_history: str,
    notebook_content: str,
    token_budget: int,
) -> str:
    """
    Format the notebook update prompt.

    Args:
        color: The player's color
        result: Game result
        your_score: Player's final score
        opponent_score: Opponent's final score
        move_history: Comma-separated move history
        notebook_content: Current notebook content
        token_budget: Token budget for notebook

    Returns:
        Formatted update prompt
    """
    # Determine result string
    if result == GameResult.DRAW:
        result_str = "Draw"
    elif (result == GameResult.BLACK_WINS and color == Color.BLACK) or \
         (result == GameResult.WHITE_WINS and color == Color.WHITE):
        result_str = "Win"
    else:
        result_str = "Loss"

    notebook_text = notebook_content if notebook_content else "(empty)"

    return NOTEBOOK_UPDATE_PROMPT.format(
        colour=color.value.capitalize(),
        symbol=color.symbol,
        result=result_str,
        your_score=your_score,
        opponent_score=opponent_score,
        move_history=move_history,
        notebook=notebook_text,
        token_budget=token_budget,
    )
