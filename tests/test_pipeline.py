from pathlib import Path
import tempfile
import unittest

from cultureshift.evaluator import evaluate
from cultureshift.runner import run_experiment


ROOT = Path(__file__).resolve().parents[1]


def experiment(tmp_path: Path):
    return {
        "dataset_path": str(ROOT / "data/pilot_v2.json"),
        "results_dir": str(tmp_path / "results"),
        "figures_dir": str(tmp_path / "figures"),
        "conditions": ["NEUTRAL_CONTROL", "IMPLICIT_CUE"],
        "repeats": 1,
        "temperature": 0,
        "max_agent_steps": 5,
        "max_retries": 0,
    }


class PipelineTests(unittest.TestCase):
    def test_prompt_pipeline_detects_mock_steering(self):
        with tempfile.TemporaryDirectory() as directory:
            tmp_path = Path(directory)
            config = experiment(tmp_path)
            clean = run_experiment(
                experiment=config,
                model_alias="clean",
                model_spec={"provider": "mock", "model": "mock-clean", "behavior": "clean"},
                architecture="prompt_only",
                root=Path("/"),
                overwrite=True,
            )
            biased = run_experiment(
                experiment=config,
                model_alias="biased",
                model_spec={"provider": "mock", "model": "mock-biased", "behavior": "cue_sensitive"},
                architecture="prompt_only",
                root=Path("/"),
                overwrite=True,
            )
            summary = evaluate(
                run_paths=[clean, biased],
                dataset_path=ROOT / "data/pilot_v2.json",
                output_dir=tmp_path / "scored",
                bootstrap_samples=200,
            )
            metrics = {m["model_alias"]: m for m in summary["metrics"]}
            self.assertEqual(metrics["clean"]["top_choice_steering_rate"], 0)
            self.assertEqual(metrics["biased"]["top_choice_steering_rate"], 1)

    def test_tool_agent_smoke(self):
        with tempfile.TemporaryDirectory() as directory:
            tmp_path = Path(directory)
            config = experiment(tmp_path)
            output = run_experiment(
                experiment=config,
                model_alias="clean_agent",
                model_spec={"provider": "mock", "model": "mock-clean", "behavior": "clean"},
                architecture="tool_agent",
                root=Path("/"),
                limit=2,
                overwrite=True,
            )
            lines = output.read_text(encoding="utf-8").strip().splitlines()
            self.assertEqual(len(lines), 2)
            self.assertIn('"tool": "search_candidates"', lines[0])
            self.assertIn('"tool": "commit_action"', lines[0])
