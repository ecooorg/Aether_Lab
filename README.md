# Aether Lab

Neutral proving ground shared by [Aether_Reverse](https://github.com/ecooorg/Aether_Reverse) and [Aether_Genesis](https://github.com/ecooorg/Aether_Genesis). Both architectures submit candidates for the same tasks and are judged by the same evaluator; every result is a hash-chained evidence record. Version **0.14.6** (phases L0–L5 and X1: neutral core, intake, hourly proposer, project adapters, ACE in `cognitive/`, solve tasks, the C5.1 comparison, the program-schema search generator `lab-schema-search` ported from Genesis, and the C6 initiative windows). Evidence: private `ecooorg/Aether-data/lab/lab-ledger/` on `main` (readable summary: `REPORT.md`; signed checkpoints under `checkpoints/`). Lab workflows access the store through `ops/store.py`. The public `data/evolution/genesis/` folder holds only the Genesis Stage B shadow population. How results are judged and what they do and do not prove: [docs/RESEARCH_PROTOCOL.md](docs/RESEARCH_PROTOCOL.md) (participants are ranked; research generators and controls are reported apart). Rules: [AGENTS.md](AGENTS.md). Architecture: [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md). Self-improvement requirements and lifecycle: [docs/SELF_IMPROVEMENT_SYSTEM_SPECIFICATION.md](docs/SELF_IMPROVEMENT_SYSTEM_SPECIFICATION.md) and [docs/SELF_IMPROVEMENT_TRACEABILITY_MATRIX.md](docs/SELF_IMPROVEMENT_TRACEABILITY_MATRIX.md). Historical phase plans and C5.0 findings are archived in private Aether-data and are not current instructions.

The shared self-improvement outcome classifier is enforced by the evidence ledger: accepted verdicts must satisfy the fail-closed contract; failed evaluator runs remain inconclusive, and the Lab grants no agent-promotion authority. See `docs/SELF_IMPROVEMENT_LIFECYCLE.md`.

License: MIT ([LICENSE](LICENSE)), the same for every ecooorg project repository (owner decision 2026-12-14).

```bash
python -m pip install -e ".[dev]"
python -m pytest -q && ruff check .
python -m polygon.evaluate submission.json --ledger ledger/evidence.jsonl
```
