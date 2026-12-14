# Aether Lab

Neutral proving ground shared by [Aether_Reverse](https://github.com/ecooorg/Aether_Reverse) and [Aether_Genesis](https://github.com/ecooorg/Aether_Genesis). Both architectures submit candidates for the same tasks and are judged by the same evaluator; every result is a hash-chained evidence record. Version **0.1.0** (phase L0: neutral core). Rules: [AGENTS.md](AGENTS.md). Plan: [docs/PLAN.md](docs/PLAN.md). Architecture: [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md).

```bash
python -m pip install -e ".[dev]"
python -m pytest -q && ruff check .
python -m polygon.evaluate submission.json --ledger ledger/evidence.jsonl
```
