# Othello Notebook Learning Tournament

An experimental reinforcement learning system where LLM agents learn to play Othello by maintaining and curating strategic notebooks. Unlike traditional RL which updates model weights, agents record learned strategies, heuristics, and principles in a constrained text document that evolves through gameplay.

## The Hypothesis

**Explicit textual learning provides measurable advantage over implicit knowledge alone.**

By forcing agents to articulate their strategies in writing, we can:
- Observe strategy evolution across generations
- Measure whether accumulated textual learning improves win-rate
- Analyse what strategic concepts emerge and persist

## How It Works

1. **Population**: 20 LLM agents start with blank notebooks (500 token budget)
2. **Tournament**: Round-robin competition - every agent plays every other agent
3. **Learning**: After each game, agents update their notebooks based on what they learned
4. **Selection**: Top 10 performers survive; their notebooks propagate to the next generation
5. **Evolution**: Over 50 generations, selection pressure favours notebooks that contribute to wins

```
Generation 1          Generation 2          Generation N
┌─────────────┐      ┌─────────────┐      ┌─────────────┐
│ 20 agents   │      │ 20 agents   │      │ 20 agents   │
│ (blank)     │ ──▶  │ (inherited) │ ──▶  │ (evolved)   │
└─────────────┘      └─────────────┘      └─────────────┘
     │                     │                     │
  Round-robin           Round-robin           Round-robin
  tournament            tournament            tournament
     │                     │                     │
     ▼                     ▼                     ▼
  Top 10 survive       Top 10 survive       Final evaluation
  & reproduce          & reproduce          vs vanilla agent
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

# Set up API key
cp .env.example .env
# Edit .env and add your OPENAI_API_KEY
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
  games_per_pairing: 3         # Games per match

notebook:
  token_budget: 500            # Max tokens per notebook

model:
  provider: openai             # openai, anthropic, or google
  model_name: gpt-4o-mini      # Specific model
  temperature: 0.7
```

## Output

After a tournament completes:

| File | Description |
|------|-------------|
| `results/tournament.xlsx` | Excel workbook with head-to-head results, rankings, lineage |
| `results/notebooks.json` | All notebook contents across generations |
| `results/games.json` | Complete game records for replay |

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
├── tests/              # Unit tests
├── config.yaml         # Configuration
└── main.py             # CLI entry point
```

## Supported LLM Providers

- **OpenAI**: gpt-4o, gpt-4o-mini, gpt-4-turbo, gpt-3.5-turbo
- **Anthropic**: claude-sonnet-4, claude-haiku
- **Google**: gemini-1.5-pro, gemini-1.5-flash

## Success Criteria

1. Tournament completes 50 generations (or early stops on convergence)
2. Clear win-rate trend visible across generations
3. Top notebook model demonstrates >55% win-rate vs vanilla
4. Notebook content shows recognisable strategic evolution

## Future Extensions

- Mid-game notebook updates (tighter credit assignment)
- Scaled notebook budgets (500, 1000, 2000 token variants)
- Cross-provider tournaments (Claude vs GPT vs Gemini)
- Explicit mutation/crossover in reproduction phase

## License

MIT

## Acknowledgements

Built with Claude Code.
