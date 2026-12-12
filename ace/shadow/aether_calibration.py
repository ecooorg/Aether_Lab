"""B4 (H5, shadow): walk-forward Brier score of ACE's transition model on Aether's test-evolution attempt archive.

Input is a read-only copy of ``aether/state/test_evolution_trial.json`` from ``Aether_Reverse`` (the H1 archive). Each
archived attempt with ``features`` becomes one ACE observation: context = target file, family = metric id, action
``attempt``, success = status ``test_validated``. Every attempt is predicted from the attempts before it, then
observed, exactly as ``aether.core.outcome_predictor.walk_forward`` scores its own model (same scored set: attempts with
features, never the first one). The result is a number for a human decision; it changes nothing in production.
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any

from ace.world_model.transitions import Transitions
from ace.world_model.uncertainty import brier, calibration_table

SCHEMA = "ace-aether-calibration@1"
ACTION = "attempt"


def load_history(path: Path) -> list[dict[str, Any]]:
    """Archived attempts of the state file; an unreadable or malformed file gives an empty history (fail closed)."""
    try:
        record = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return []
    if not isinstance(record, dict) or not isinstance(record.get("attempt_history"), list):
        return []
    return [item for item in record["attempt_history"] if isinstance(item, dict)]


def walk_forward(history: list[dict[str, Any]]) -> dict[str, Any]:
    model = Transitions()
    pairs: list[tuple[float, bool]] = []
    base: list[tuple[float, bool]] = []
    for index, item in enumerate(history):
        features = item.get("features")
        success = item.get("status") == "test_validated"
        if isinstance(features, dict) and index > 0:
            before = history[:index]
            rate = (sum(1 for row in before if row.get("status") == "test_validated") + 1.0) / (len(before) + 2.0)
            prediction = model.predict(str(features.get("target")), str(features.get("metric_id")), ACTION)
            pairs.append((prediction.p_success, success))
            base.append((rate, success))
        if isinstance(features, dict):
            model.observe(str(features.get("target")), str(features.get("metric_id")), ACTION, success)
    if not pairs:
        return {"schema": SCHEMA, "scored": 0}
    return {"schema": SCHEMA, "scored": len(pairs), "brier_ace": round(brier(pairs), 4), "brier_base": round(brier(base), 4),
            "better_than_base": brier(pairs) < brier(base), "table": calibration_table(pairs), "mode": "shadow"}


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--archive", required=True, help="copy of Aether's aether/state/test_evolution_trial.json")
    parser.add_argument("--out", required=True)
    args = parser.parse_args(argv)
    result = walk_forward(load_history(Path(args.archive)))
    Path(args.out).write_text(json.dumps(result, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(json.dumps({k: v for k, v in result.items() if k != "table"}, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
