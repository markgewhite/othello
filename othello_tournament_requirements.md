# Othello Notebook Learning Tournament

## Project Overview

An experimental reinforcement learning system where LLM agents learn to play Othello by maintaining and curating a strategic notebook. Unlike traditional RL which updates model weights, agents record learned strategies, heuristics, and principles in a constrained text document that evolves through gameplay.

The hypothesis: explicit textual learning provides measurable advantage over implicit knowledge alone.

### Goals

1. Run multi-generational tournaments where notebook-equipped models play each other
2. Apply evolutionary selection pressure - successful notebooks propagate, unsuccessful ones are eliminated
3. Measure whether accumulated textual learning improves win-rate against vanilla (no notebook) models
4. Provide tools for analysing strategy evolution and replaying games

---

## Game: Othello

### Rules

- 8×8 board
- Two players: Black (plays first) and White
- Starting position: 4 discs in centre (D4, E5 = White; D5, E4 = Black)
- On each turn, player places a disc to bracket opponent discs horizontally, vertically, or diagonally
- All bracketed discs flip to the placing player's colour
- If a player has no legal move, they pass
- Game ends when neither player can move
- Winner: player with most discs

### Board Representation

Text format for LLM consumption:

```
  A B C D E F G H
1 . . . . . . . .
2 . . . . . . . .
3 . . . X . . . .
4 . . . X X . . .
5 . . . O O . . .
6 . . . . . . . .
7 . . . . . . . .
8 . . . . . . . .
```

- `X` = Black
- `O` = White
- `.` = Empty

---

## Tournament Design

### Population

| Parameter | Value |
|-----------|-------|
| Models per generation | 20 |
| Starting notebooks | Blank (empty string) |
| Notebook token budget | 500 tokens |

### Round-Robin Structure

- Each model plays every other model
- Pairings per generation: 190 (20 choose 2)
- Games per pairing: 3
- Colour assignment: Game 1 as Black, Game 2 as White, Game 3 random
- Total games per generation: 570

### Selection and Reproduction

- Metric: Win-rate (wins + 0.5 × draws) / total games
- Top 10 models survive
- Survivors duplicate to restore population to 20
- Children start with identical notebooks, diverge through different game experiences

### Generations

- Maximum: 50 generations
- Early stopping: Mean pairwise cosine similarity of top 10 notebooks exceeds 0.9

### Checkpointing

- Save full population state every 5 generations
- Checkpoint includes: all notebooks, lineage data, cumulative statistics

---

## Model Configuration

### Provider Support

System must support multiple LLM providers:
- Anthropic (Claude)
- OpenAI (GPT)
- Google (Gemini)

Initial tournaments use single provider/model. Architecture supports mixing.

### Model Properties

```
{
  "provider": "anthropic" | "openai" | "google",
  "model": "claude-sonnet-4-20250514" | "gpt-4o" | "gemini-1.5-pro",
  "api_key_env": "ANTHROPIC_API_KEY",
  "temperature": 0.7,
  "max_response_tokens": 150,
  "timeout_seconds": 30
}
```

### Invalid Move Handling

1. First attempt: Parse response for move coordinates
2. If invalid/illegal: Retry once with error feedback
3. If still invalid: Select random legal move

---

## Notebook System

### Constraints

- Maximum budget: 500 tokens
- Model must rewrite entire notebook on each update (no appending)
- Updates occur post-game only

### Content

Model determines what to record. Expected content types:
- Strategic principles
- Positional heuristics
- Pattern recognition
- Failure cataloguing

### Evolution

- Notebooks start blank
- Each game provides learning opportunity
- Selection pressure favours notebooks that contribute to wins
- Surviving notebooks propagate to next generation

---

## Prompt Templates

### System Prompt (Game)

```
You are playing Othello against an opponent.

Rules:
- 8×8 board
- You place a disc to bracket opponent discs horizontally, vertically, or diagonally
- Bracketed discs flip to your colour
- If you cannot make a legal move, you pass
- Game ends when neither player can move
- Most discs wins

You are playing as {colour} ({symbol}). Your opponent is {opponent_colour} ({opponent_symbol}).

Your strategic notebook:
{notebook}

Use insights from your notebook to inform your play. Each turn you will receive the current board, your legal moves, and the opponent's last move. Respond with only your move coordinates (e.g., "D3").
```

### Turn Prompt (First Move)

```
Game start.

{board}

Legal moves: {legal_moves}

Your move:
```

### Turn Prompt (Subsequent Moves)

```
{opponent_symbol} played: {last_move}

{board}

Legal moves: {legal_moves}

Your move:
```

### Notebook Update Prompt (Separate Conversation)

```
You just completed an Othello game.

You played: {colour} ({symbol})
Result: {result} ({your_score}-{opponent_score})

Game moves:
{move_history}

Your current strategic notebook:
{notebook}

Update your notebook based on what you learned. Include strategies, heuristics, or principles for winning. You must rewrite the entire notebook within {token_budget} tokens.

Output only the new notebook contents.
```

---

## Evaluation Phase

### Baseline Measurement

Before tournament:
- Two vanilla models (no notebook) play 9 games
- Establishes expected ~50% baseline
- Colour assignment: 4 Black, 4 White, 1 random

### Post-Tournament Evaluation

After final generation:
- Top ranked model plays 9 games against vanilla
- Colour assignment: 4 Black, 4 White, 1 random
- Measure win-rate improvement over baseline

---

## Model Naming Convention

### Format

`M{nn}G{nn}` where:
- `M{nn}` = Model number (01-20) within generation
- `G{nn}` = Generation number (01-50)

### Examples

- `M01G01` = Model 1, Generation 1
- `M15G07` = Model 15, Generation 7

### Lineage Tracking

Model numbers reset each generation. Lineage (parent-child relationships) tracked in metadata, not encoded in name.

---

## Data Storage and Output

### Excel Workbook

#### Sheet: "Generation_{N}" (one per generation)

Grid showing head-to-head results:

|  | M01 | M02 | ... | M20 | W | D | L | Win% | Rank |
|--|-----|-----|-----|-----|---|---|---|------|------|
| M01 | - | 2-1-0 | ... | 1-0-2 | 28 | 3 | 26 | 51.8% | 9 |
| M02 | 0-1-2 | - | ... | 3-0-0 | 31 | 5 | 21 | 58.8% | 4 |

- Cell format: W-D-L from row model's perspective
- Summary columns: total Wins, Draws, Losses, Win%, Rank

#### Sheet: "Summary"

| Generation | Top Model | Top Win% | Mean Win% | Notebook Similarity | Surviving Lineages |
|------------|-----------|----------|-----------|---------------------|-------------------|
| 1 | M07G01 | 64.2% | 50.0% | 0.12 | 10 |
| 2 | M01G02 | 67.5% | 50.0% | 0.23 | 8 |

#### Sheet: "Lineage"

| Model | Generation | Parent | Ancestor |
|-------|------------|--------|----------|
| M01G01 | 1 | - | M01G01 |
| M01G02 | 2 | M07G01 | M07G01 |

#### Sheet: "Games"

| Game_ID | Generation | Black | White | Result | Black_Score | White_Score | Move_Count | Moves |
|---------|------------|-------|-------|--------|-------------|-------------|------------|-------|
| G01_0001 | 1 | M01G01 | M02G01 | B | 38 | 26 | 52 | D3,C3,C4,... |

- Result: B (Black wins), W (White wins), D (Draw)
- Moves: Comma-separated sequence

#### Sheet: "Evaluation"

| Model | vs Vanilla Wins | vs Vanilla Losses | vs Vanilla Draws | Win% | vs Baseline |
|-------|-----------------|-------------------|------------------|------|-------------|
| M03G50 | 6 | 2 | 1 | 72.2% | +22.2% |

### JSON Notebook Archive

```json
{
  "tournament_id": "uuid",
  "config": {
    "notebook_budget": 500,
    "generations": 50,
    "models_per_generation": 20
  },
  "generations": {
    "1": {
      "M01G01": {
        "parent": null,
        "ancestor": "M01G01",
        "notebook_initial": "",
        "notebook_final": "Corner control is paramount...",
        "wins": 28,
        "draws": 3,
        "losses": 26,
        "rank": 9,
        "survived": false
      }
    }
  }
}
```

---

## Game Replay Interface

### Web-Based Viewer

Simple HTML/CSS/JavaScript page for reviewing games.

### Features

- Dropdown to select game by ID (shows players and result)
- Visual board rendering
- Keyboard controls:
  - `←` Previous move
  - `→` Next move
  - `Space` Toggle auto-play
- Display:
  - Current move number / total moves
  - Current score
  - Last move highlighted on board
  - Full move list with current position indicated
- Load game data from JSON export

### Data Source

Games exported from "Games" sheet as JSON array, or served from local file.

---

## Technical Requirements

### Language and Environment

- Python 3.10+
- No GUI dependencies for core tournament engine (headless operation)

### Dependencies

Core:
- `httpx` or `requests` for API calls
- `openpyxl` for Excel generation
- `numpy` for similarity calculations
- `tiktoken` or equivalent for token counting

Optional:
- `sentence-transformers` for notebook embedding similarity

### Project Structure

```
othello_tournament/
├── src/
│   ├── game/
│   │   ├── othello.py         # Game engine
│   │   └── board.py           # Board representation
│   ├── tournament/
│   │   ├── tournament.py      # Tournament orchestration
│   │   ├── generation.py      # Generation management
│   │   └── selection.py       # Selection and reproduction
│   ├── models/
│   │   ├── base.py            # Abstract model interface
│   │   ├── anthropic.py       # Anthropic implementation
│   │   ├── openai.py          # OpenAI implementation
│   │   └── google.py          # Google implementation
│   ├── notebook/
│   │   ├── notebook.py        # Notebook management
│   │   └── similarity.py      # Embedding and comparison
│   ├── output/
│   │   ├── excel.py           # Workbook generation
│   │   └── json_export.py     # JSON export
│   └── config.py              # Configuration management
├── replay/
│   ├── index.html             # Replay interface
│   ├── replay.js              # Replay logic
│   └── style.css              # Styling
├── tests/
├── config.yaml                # Tournament configuration
├── requirements.txt
└── main.py                    # Entry point
```

### Configuration File (config.yaml)

```yaml
tournament:
  generations: 50
  models_per_generation: 20
  games_per_pairing: 3
  checkpoint_frequency: 5
  early_stopping_similarity: 0.9

notebook:
  token_budget: 500

model:
  provider: anthropic
  model_name: claude-sonnet-4-20250514
  temperature: 0.7
  max_response_tokens: 150
  timeout_seconds: 30

evaluation:
  games_vs_vanilla: 9
  baseline_games: 9

output:
  workbook_path: results/tournament.xlsx
  notebook_json_path: results/notebooks.json
  games_json_path: results/games.json
```

---

## Execution Modes

### Full Tournament

```bash
python main.py run --config config.yaml
```

### Resume from Checkpoint

```bash
python main.py resume --checkpoint checkpoints/gen_25.json
```

### Evaluation Only

```bash
python main.py evaluate --model M03G50 --notebook notebooks.json
```

### Export Games for Replay

```bash
python main.py export-games --output replay/games.json
```

---

## Success Criteria

1. Tournament completes 50 generations (or early stops on convergence)
2. Clear win-rate trend visible across generations
3. Top notebook model demonstrates >55% win-rate vs vanilla (statistically significant improvement)
4. Notebook content shows recognisable strategic evolution
5. Game replay functions correctly for any recorded game

---

## Future Extensions

- Mid-game notebook updates (tighter credit assignment)
- Scaled notebook budgets (500, 1000, 2000 token variants)
- Cross-provider tournaments (Claude vs GPT vs Gemini notebooks)
- Explicit mutation/crossover in reproduction phase
- Historical Black vs White win-rate tracking in notebook context
