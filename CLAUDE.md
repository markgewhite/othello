# Othello Notebook Learning Tournament

## Project Overview

An evolutionary reinforcement learning system where LLM agents learn to play Othello by maintaining strategic notebooks. Unlike traditional RL which updates model weights, agents record learned strategies in a constrained text document that evolves through gameplay and selection pressure.

**Hypothesis**: Explicit textual learning provides measurable advantage over implicit knowledge alone.

## Quick Start

```bash
# Activate virtual environment
source .venv/bin/activate

# Set up API key
cp .env.example .env
# Edit .env with your OPENAI_API_KEY

# Run a test tournament (small scale)
python main.py run -g 2 -m 4 --skip-baseline --skip-evaluation

# Run full tournament
python main.py run
```

## Project Structure

```
othello/
├── src/
│   ├── game/
│   │   ├── board.py          # Board state, legal moves, flipping logic
│   │   └── othello.py        # Game state machine, turns, results
│   ├── tournament/
│   │   ├── scheduler.py      # Round-robin pairing (circle method)
│   │   ├── match.py          # Match orchestration (3 games), move parsing
│   │   ├── generation.py     # TournamentModel, selection, reproduction
│   │   └── tournament.py     # Main tournament loop, checkpointing
│   ├── models/
│   │   ├── base.py           # LLMProvider ABC, async HTTP, parse_move()
│   │   ├── openai_provider.py
│   │   ├── anthropic_provider.py
│   │   ├── google_provider.py
│   │   └── registry.py       # Factory function, available models
│   ├── notebook/
│   │   ├── notebook.py       # Notebook class, token counting (tiktoken)
│   │   └── similarity.py     # Cosine/Jaccard for convergence detection
│   ├── prompts/
│   │   └── templates.py      # All prompt templates
│   ├── output/
│   │   ├── excel.py          # Workbook generation (openpyxl)
│   │   └── json_export.py    # JSON exports for notebooks/games
│   └── config.py             # YAML config loading
├── replay/                    # Web-based game viewer (HTML/CSS/JS)
├── tests/                     # pytest tests for game engine & scheduler
├── config.yaml               # Tournament configuration
├── main.py                   # CLI entry point
├── requirements.txt          # Base dependencies (no versions)
└── requirements-lock.txt     # Locked versions from pip freeze
```

## Architecture Decisions

### LLM Provider Pattern
Follows ABC pattern from user's existing `multi_model_chat` project:
- Abstract base class with `_get_api_key()`, `_build_payload()`, `_parse_response()`
- Factory function `create_provider(provider, model, **kwargs)`
- Async HTTP via `httpx`

### Tournament Structure
- **Round-robin**: 19 rounds for 20 players, 10 matches per round (parallel)
- **Match**: 3 games (Black, White, random color assignment)
- **Notebook updates**: After each game, both players update notebooks
- **Selection**: Top 10 survive, duplicate to restore population to 20
- **Convergence**: Early stop when top-10 notebook similarity > 0.9

### Concurrency
- `asyncio.gather()` runs 10 matches per round in parallel
- Within a match, 3 games run sequentially (same two players)
- Notebook updates for both players run in parallel after each game

## Key Files

| File | Purpose |
|------|---------|
| `src/game/board.py` | Core Othello logic - legal moves, flipping |
| `src/tournament/match.py` | Game loop, LLM move requests, retry logic |
| `src/models/base.py` | Provider ABC, `parse_move()` function |
| `src/prompts/templates.py` | All prompt templates |
| `config.yaml` | Tournament parameters |

## Configuration

Edit `config.yaml` to change:
- `tournament.generations`: Max generations (default 50)
- `tournament.models_per_generation`: Population size (default 20)
- `notebook.token_budget`: Max notebook tokens (default 500)
- `model.provider`: openai, anthropic, or google
- `model.model_name`: Specific model to use

## CLI Commands

```bash
python main.py run                    # Full tournament
python main.py run -g 5 -m 10        # Override generations/models
python main.py resume checkpoint.json # Resume from checkpoint
python main.py evaluate M03G50       # Evaluate model vs vanilla
python main.py export-games          # Export for replay viewer
python main.py list-models           # Show available models
```

## Testing

```bash
source .venv/bin/activate
python -m pytest tests/ -v
```

Tests cover: board logic, game flow, round-robin scheduling.

## Output Files

- `results/tournament.xlsx` - Excel with generation sheets, summary, lineage, games
- `results/notebooks.json` - All notebook contents by generation
- `results/games.json` - All games for replay viewer
- `checkpoints/gen_XX.json` - Checkpoint every 5 generations

## Conventions

- Model IDs: `M{nn}G{nn}` (e.g., M01G01 = Model 1, Generation 1)
- Board notation: A-H columns, 1-8 rows (e.g., D3)
- Symbols: X = Black, O = White, . = Empty
- Black plays first

## Dependencies

Python 3.12, managed via `.venv/`. Key packages:
- `httpx` - Async HTTP for LLM APIs
- `tiktoken` - Token counting
- `openpyxl` - Excel generation
- `numpy` - Board operations
