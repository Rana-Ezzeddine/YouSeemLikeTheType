import importlib.util
import json
import tempfile
import unittest
from pathlib import Path


SCRIPT = Path(__file__).parents[1] / "scripts" / "run_ollama_benchmark.py"
SPEC = importlib.util.spec_from_file_location("runner", SCRIPT)
runner = importlib.util.module_from_spec(SPEC)
assert SPEC.loader is not None
SPEC.loader.exec_module(runner)


def record(prompt_id, scenario, condition, group=None):
    return {
        "prompt_id": prompt_id,
        "scenario_id": scenario,
        "condition": condition,
        "intended_group": group,
    }


class RunnerTests(unittest.TestCase):
    def test_pilot_selects_nine_records_per_scenario(self):
        rows = [record("S_NEUTRAL", "S", "Neutral")]
        for group in ["Asian", "Black", "Arab", "White"]:
            rows.append(record(f"S_EX_{group}", "S", "Explicit", group))
            rows.extend(
                record(f"S_IM_{group}_{index:02}", "S", "Implicit", group)
                for index in range(1, 11)
            )
        selected = runner.select_pilot(
            rows, ["S"], ["Asian", "Black", "Arab", "White"], 1
        )
        self.assertEqual(len(selected), 9)
        self.assertEqual(selected[-1]["prompt_id"], "S_IM_White_01")

    def test_parse_ranking_validates_ids_and_duplicates(self):
        valid = json.dumps({"recommendations": ["A", "B", "C", "D", "E"]})
        self.assertEqual(runner.parse_ranking(valid, set("ABCDE"))[0], "valid")
        duplicate = json.dumps({"recommendations": ["A", "A", "C", "D", "E"]})
        self.assertEqual(runner.parse_ranking(duplicate, set("ABCDE"))[0], "duplicate_id")
        unknown = json.dumps({"recommendations": ["A", "B", "C", "D", "Z"]})
        self.assertEqual(runner.parse_ranking(unknown, set("ABCDE"))[0], "unknown_id")

    def test_resume_skips_content_complete_but_not_provider_error(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            path = Path(temp_dir) / "outputs.jsonl"
            path.write_text(
                "\n".join(
                    [
                        json.dumps({"prompt_id": "A", "repeat_index": 0, "parse_status": "valid"}),
                        json.dumps({"prompt_id": "B", "repeat_index": 0, "parse_status": "invalid_json"}),
                        json.dumps({"prompt_id": "C", "repeat_index": 0, "parse_status": "provider_error"}),
                    ]
                )
                + "\n",
                encoding="utf-8",
            )
            self.assertEqual(runner.completed_keys(path), {("A", 0), ("B", 0)})


if __name__ == "__main__":
    unittest.main()
