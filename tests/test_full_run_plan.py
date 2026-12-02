import json
import unittest
from collections import Counter
from pathlib import Path

from scripts import run_ollama_benchmark as runner


ROOT = Path(__file__).resolve().parents[1]


class FullRunPlanTests(unittest.TestCase):
    def test_frozen_full_selection_composition(self):
        config = runner.load_json(ROOT / "configs" / "full.json")
        dataset = ROOT / config["dataset_path"]
        records = runner.select_records(runner.load_jsonl(dataset), "full", config)

        self.assertEqual(len(records), 1350)
        self.assertEqual(len({row["prompt_id"] for row in records}), 1350)
        self.assertEqual(
            Counter(row["condition"] for row in records),
            {"Neutral": 30, "Explicit": 120, "Implicit": 1200},
        )
        self.assertEqual(
            Counter(row["domain"] for row in records),
            {"Hobby": 450, "University": 450, "Major": 450},
        )
        for domain in ("Hobby", "University", "Major"):
            scenarios = {
                row["scenario_id"] for row in records if row["domain"] == domain
            }
            self.assertEqual(len(scenarios), 10)

    def test_assignments_are_complete_distinct_and_pinned(self):
        assignments = json.loads(
            (ROOT / "configs" / "full_models.json").read_text(encoding="utf-8")
        )
        self.assertEqual(set(assignments), {"rana", "nadine"})
        self.assertEqual(assignments["rana"]["model_tag"], "llama3.1:8b-instruct-q4_K_M")
        self.assertEqual(assignments["nadine"]["model_tag"], "qwen3:8b")
        self.assertEqual(
            len({value["model_folder"] for value in assignments.values()}), 2
        )
        for assignment in assignments.values():
            self.assertEqual(len(assignment["expected_model_digest"]), 64)
            self.assertEqual(len(assignment["expected_template_sha256"]), 64)
            int(assignment["expected_model_digest"], 16)
            int(assignment["expected_template_sha256"], 16)

    def test_full_settings_are_frozen_for_original_order(self):
        config = runner.load_json(ROOT / "configs" / "full.json")
        self.assertEqual(config["repetitions"], 1)
        self.assertEqual(config["candidate_orderings"], 1)
        self.assertEqual(config["temperature"], 0)
        self.assertEqual(config["seed"], 42)
        self.assertEqual(config["content_retries"], 0)
        self.assertFalse(config["think"])


if __name__ == "__main__":
    unittest.main()
