# Othello Notebook Learning Tournament

An experimental reinforcement learning system where LLM agents learn to play Othello by maintaining and curating strategic notebooks. Unlike traditional RL which updates model weights, agents record learned strategies, heuristics, and principles in a constrained text document that evolves through gameplay.

## The Hypothesis

**Explicit textual learning provides measurable advantage over implicit knowledge alone.**

By forcing agents to articulate their strategies in writing, we can:
- Observe strategy evolution across generations
- Measure whether accumulated textual learning improves win-rate
- Analyse what strategic concepts emerge and persist

## How It Works

1. **Population**: LLM agents start with blank notebooks (500 token budget)
2. **Tournament**: Round-robin competition - every agent plays every other agent (6 games each, alternating colours)
3. **Learning**: After each game, agents update their notebooks based on what they learned
4. **Selection**: Top performers survive; their notebooks propagate to the next generation
5. **Evolution**: Over multiple generations, selection pressure favours notebooks that contribute to wins
6. **Evaluation**: Final winner plays against vanilla opponents (optionally with fresh ad-hoc strategies)

```
Generation 1          Generation 2          Generation N
┌─────────────┐      ┌─────────────┐      ┌─────────────┐
│ N agents    │      │ N agents    │      │ N agents    │
│ (blank)     │ ──▶  │ (inherited) │ ──▶  │ (evolved)   │
└─────────────┘      └─────────────┘      └─────────────┘
     │                     │                     │
  Round-robin           Round-robin           Round-robin
  tournament            tournament            tournament
     │                     │                     │
     ▼                     ▼                     ▼
  Top half survives    Top half survives    Final evaluation
  & reproduces         & reproduces         vs vanilla
```

## Installation

```bash
# Clone the repository
git clone https://github.com/yourusername/othello.git
cd othello

# Create virtual environment (Python 3.12)
python3.12 -m venv .venv
source .venv/bin/activate

# Install dependencies
pip install -r requirements.txt

# Set up API keys
cp .env.example .env
# Edit .env and add API keys for your chosen provider:
#   OPENAI_API_KEY, ANTHROPIC_API_KEY, or GOOGLE_API_KEY
```

## Usage

### Run a Tournament

```bash
# Full tournament (50 generations, 20 models) - takes many hours
python main.py run

# Quick test run
python main.py run -g 2 -m 4

# Skip baseline/evaluation for faster testing
python main.py run -g 5 -m 10 --skip-baseline --skip-evaluation
```

### Other Commands

```bash
python main.py list-models              # Show available LLM models
python main.py evaluate M03G50          # Test a trained model vs vanilla
python main.py export-games             # Export games for replay viewer
python main.py resume checkpoint.json   # Resume from checkpoint
```

## Configuration

Edit `config.yaml` to customise:

```yaml
tournament:
  generations: 50              # Max generations
  models_per_generation: 20    # Population size
  games_per_pairing: 6         # Games per match (alternating colours)
  checkpoint_frequency: 5      # Save checkpoint every N generations
  early_stopping_similarity: 0.9  # Stop when notebooks converge

notebook:
  token_budget: 500            # Max tokens per notebook

model:
  provider: google             # openai, anthropic, or google
  model_name: gemini-2.0-flash-lite  # Specific model
  temperature: 0.7
  max_response_tokens: 150     # Max tokens per move response
  timeout_seconds: 30          # API timeout per request
  max_concurrent_requests: 10  # Rate limiting (concurrent API calls)

evaluation:
  games_vs_vanilla: 10         # Games for final evaluation
  baseline_games: 10           # Games for baseline (vanilla vs vanilla)
  vanilla_self_strategy: true  # Vanilla generates ad-hoc strategy per game
```

### Vanilla Self-Strategy Mode

When `vanilla_self_strategy: true`, the vanilla opponent generates a fresh ad-hoc strategy before each game using the same token budget as evolved notebooks. This tests whether evolved strategies beat arbitrary strategies, not just a model with no strategy at all.

When disabled, vanilla plays with no notebook (pure implicit knowledge).

### Rate Limiting

The system includes built-in rate limiting to handle API throttling:

- **Concurrent request limit**: Controlled by `max_concurrent_requests` (default 10)
- **Exponential backoff**: Automatic retry with jitter on 429 errors
- **Retry-After header**: Respected when provided by the API

If you encounter frequent rate limit errors, reduce `max_concurrent_requests` in config.yaml.

## Output

After a tournament completes:

| File | Description |
|------|-------------|
| `results/tournament.xlsx` | Excel workbook with head-to-head results, rankings, lineage |
| `results/notebooks.json` | All notebook contents across generations |
| `results/games.json` | Complete game records for replay |
| `results/evaluation.json` | Evaluation results including vanilla strategies (if enabled) |
| `logs/tournament.log` | Detailed debug log with timestamps |
| `checkpoints/gen_XX.json` | Checkpoint files every N generations |

### Replay Viewer

Open `replay/index.html` in a browser to review games:
- Load `results/games.json`
- Step through moves with keyboard (← → Space)
- See board state and score at each position

## Project Structure

```
othello/
├── src/
│   ├── game/           # Othello engine
│   ├── tournament/     # Tournament orchestration
│   ├── models/         # LLM provider implementations
│   ├── notebook/       # Notebook management
│   ├── prompts/        # Prompt templates
│   └── output/         # Excel/JSON generation
├── replay/             # Web-based game viewer
├── results/            # Tournament output files
├── logs/               # Debug logs
├── checkpoints/        # Tournament checkpoints
├── tests/              # Unit tests
├── config.yaml         # Configuration
└── main.py             # CLI entry point
```

## Supported LLM Providers

- **OpenAI**: gpt-4o, gpt-4o-mini, gpt-4.1-nano, gpt-4-turbo, gpt-3.5-turbo
- **Anthropic**: claude-sonnet-4, claude-haiku
- **Google**: gemini-2.0-flash-lite, gemini-1.5-pro, gemini-1.5-flash

Use `python main.py list-models` to see all available models.

## Success Criteria

1. Tournament completes all generations (or early stops on convergence)
2. Clear win-rate trend visible across generations
3. Top notebook model demonstrates >55% win-rate vs vanilla (with ad-hoc strategy)
4. Notebook content shows recognisable strategic evolution

### Example Results

In a test run (8 generations, 4 models, gemini-2.0-flash-lite):
- Tournament converged at generation 5 (notebook similarity >90%)
- Winning model achieved **70% win rate** vs vanilla with ad-hoc strategies
- Baseline (ad-hoc vs ad-hoc) was **35%**
- Key evolved insight: specific square sequences (C4→C5→F3→G3→G2→F2) for corner access

See `results/analysis.md` for detailed analysis of evolved vs ad-hoc strategies.

## Future Extensions

- Mid-game notebook updates (tighter credit assignment)
- Scaled notebook budgets (500, 1000, 2000 token variants)
- Cross-provider tournaments (Claude vs GPT vs Gemini)
- Explicit mutation/crossover in reproduction phase
- Statistical significance testing with larger sample sizes
- Rule-based engine opponents for calibration

## License

MIT

## Acknowledgements

Built with Claude Code.
