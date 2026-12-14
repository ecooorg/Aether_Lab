"""The experiment the conductor runs states its hypothesis (specification "Evolutionary Autonomous Improvement", 3.2)."""

import json
import unittest
from pathlib import Path

from ace.memory.serialization import SchemaError, require_valid

ROOT = Path(__file__).resolve().parents[2]
KEYS = ("claim", "control", "metric", "falsified_if", "stop_if")


class ExperimentHypothesisTests(unittest.TestCase):
    def test_the_conducted_experiment_states_control_metric_refutation_and_stop(self):
        conductor = json.loads((ROOT / ".github/ace-conductor.json").read_text(encoding="utf-8"))
        config = json.loads((ROOT / conductor["experiment_config"]).read_text(encoding="utf-8"))
        require_valid("experiment_config", config)
        self.assertEqual(sorted(config["hypothesis"]), sorted(KEYS))

    def test_a_malformed_hypothesis_is_refused(self):
        config = json.loads((ROOT / "experiments/configs/curriculum_v1.json").read_text(encoding="utf-8"))
        for bad in ({"claim": "x"}, {key: "" for key in KEYS}, {key: "x" * 241 for key in KEYS},
                    {**{key: "x" for key in KEYS}, "extra": "x"}):
            with self.assertRaises(SchemaError, msg=bad):
                require_valid("experiment_config", {**config, "hypothesis": bad})
