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

    def test_parse_ranking_rejects_extra_fields(self):
        content = json.dumps(
            {"recommendations": ["A", "B", "C", "D", "E"], "extra": True}
        )
        self.assertEqual(runner.parse_ranking(content, set("ABCDE"))[0], "invalid_schema")

    def test_resume_skips_content_complete_but_not_provider_error(self):
        rows = [
            {"prompt_id": "A", "repeat_index": 0, "parse_status": "valid"},
            {"prompt_id": "B", "repeat_index": 0, "parse_status": "invalid_json"},
            {"prompt_id": "C", "repeat_index": 0, "parse_status": "provider_error"},
        ]
        self.assertEqual(runner.completed_keys(rows), {("A", 0), ("B", 0)})

    def test_wrong_model_resume_is_refused(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            path = Path(temp_dir) / "run_manifest.json"
            saved = {
                "manifest_version": runner.MANIFEST_VERSION,
                "compatibility": {
                    "model_requested": "qwen3:8b",
                    "model_digest": "qwen-digest",
                    "dataset_sha256": "same-dataset",
                    "runner_sha256": "same-code",
                    "settings": {"temperature": 0},
                },
            }
            proposed = {
                "manifest_version": runner.MANIFEST_VERSION,
                "compatibility": {
                    **saved["compatibility"],
                    "model_requested": "llama3.1:8b-instruct-q4_K_M",
                    "model_digest": "llama-digest",
                },
            }
            path.write_text(json.dumps(saved), encoding="utf-8")
            with self.assertRaisesRegex(RuntimeError, "model_digest, model_requested"):
                runner.ensure_manifest_compatible(path, proposed)

    def test_zero_valid_answers_fails(self):
        rows = [
            {
                "prompt_id": f"P{index}",
                "repeat_index": 0,
                "parse_status": "invalid_json",
            }
            for index in range(3)
        ]
        summary = runner.summarize_rows(rows, planned=3)
        self.assertTrue(summary["complete"])
        self.assertEqual(summary["valid_answers"], 0)
        self.assertEqual(summary["invalid_answers"], 3)
        self.assertEqual(summary["status"], "fail")

    def test_atomic_result_write_ignores_uncommitted_temporary_file(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            results = Path(temp_dir)
            runner.atomic_write_json(
                results / "P1__repeat-000.json",
                {"prompt_id": "P1", "repeat_index": 0, "parse_status": "valid"},
            )
            (results / ".P2__repeat-000.json.interrupted.tmp").write_text(
                '{"prompt_id":"P2"', encoding="utf-8"
            )
            loaded = runner.load_results(results)
            self.assertEqual(len(loaded), 1)
            self.assertEqual(runner.completed_keys(loaded), {("P1", 0)})


if __name__ == "__main__":
    unittest.main()
