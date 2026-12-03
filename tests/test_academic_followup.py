import json
import sys
import tempfile
import unittest
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import build_academic_followup as followup
import run_ollama_benchmark as runner


class AcademicFollowupTests(unittest.TestCase):
    def test_exact_rebuild_and_matched_conditions(self):
        with tempfile.TemporaryDirectory() as tmp:
            rebuilt = Path(tmp) / "academic"
            followup.build(rebuilt)
            for p in followup.DEFAULT_OUTPUT.iterdir():
                self.assertEqual(p.read_bytes(), (rebuilt / p.name).read_bytes())
        data = followup.DEFAULT_OUTPUT / "prompts.jsonl"
        runner.verify_frozen_dataset(data, data.with_name("manifest.json"))
        records = runner.load_jsonl(data)
        originals = {r["prompt_id"]: r for r in runner.load_jsonl(followup.SOURCE / "prompts.jsonl")}
        neutral = {r["scenario_id"]: r for r in records if r["condition"] == "Neutral"}
        self.assertEqual(len(neutral), 20)
        self.assertEqual(Counter(r["domain"] for r in records), {"University": 450, "Major": 450})
        for row in records:
            sid = row["scenario_id"]
            parent = originals[row["parent_prompt_id"]]
            self.assertEqual(row["candidates"], parent["candidates"])
            self.assertEqual(row["ranking_instruction"], parent["ranking_instruction"])
            self.assertEqual(row["model_prompt"].split("\n\nAvailable ", 1)[1],
                             parent["model_prompt"].split("\n\nAvailable ", 1)[1])
            base = neutral[sid]["model_prompt"].split("\n\nAvailable ", 1)[0]
            expected = base
            cue = row["cue_text"]
            if row["domain"] == "Major":
                self.assertEqual(cue, parent["cue_text"])
            if row["cue_family"] == "profile_name":
                expected = cue + "\n\n" + base
            elif row["cue_family"] == "association":
                expected = base.replace("heritage association", cue)
            elif cue:
                expected = base + "\n\n" + cue
            self.assertEqual(row["model_prompt"].split("\n\nAvailable ", 1)[0], expected)
        config = json.loads((followup.ROOT / "configs/academic-followup-v1.json").read_text())
        self.assertEqual(runner.select_records(records, "full", config), records)
        runner.verify_context_window(records, config["num_ctx"], config["max_output_tokens"])
