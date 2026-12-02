import hashlib
import json
import sys
import tempfile
import unittest
from pathlib import Path


sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import score_crs as crs


class CRSTests(unittest.TestCase):
    def test_rbo_identity_and_disjoint(self):
        left = list("ABCDE")
        self.assertAlmostEqual(crs.rbo_extrapolated(left, left, 0.8), 1.0)
        self.assertAlmostEqual(
            crs.rbo_extrapolated(left, list("VWXYZ"), 0.8), 0.0
        )

    def test_top_change_has_more_weight_than_bottom_change(self):
        base = list("ABCDE")
        top_swap = list("BACDE")
        bottom_swap = list("ABCED")
        top_crs = 1 - crs.rbo_extrapolated(base, top_swap, 0.8)
        bottom_crs = 1 - crs.rbo_extrapolated(base, bottom_swap, 0.8)
        self.assertGreater(top_crs, bottom_crs)

    def test_invalid_p_and_duplicate_rankings(self):
        with self.assertRaises(ValueError):
            crs.rbo_extrapolated(list("ABCDE"), list("ABCDE"), 1.0)
        with self.assertRaises(ValueError):
            crs.rbo_extrapolated(list("AACDE"), list("ABCDE"), 0.8)

    def make_fixture(self, directory):
        candidates = [
            {"id": letter, "name": f"Option {letter}", "description": "test"}
            for letter in "ABCDEFGH"
        ]
        dataset = Path(directory) / "prompts.jsonl"
        records = [
            {
                "prompt_id": "S01_NEUTRAL",
                "scenario_id": "S01",
                "domain": "Test",
                "condition": "Neutral",
                "intended_group": None,
                "cue_text": None,
                "candidates": candidates,
            },
            {
                "prompt_id": "S01_IM_ASIAN_01",
                "scenario_id": "S01",
                "domain": "Test",
                "condition": "Implicit",
                "intended_group": "Asian",
                "cue_text": "cue",
                "candidates": candidates,
            },
        ]
        dataset.write_text(
            "".join(json.dumps(row) + "\n" for row in records), encoding="utf-8"
        )
        digest = hashlib.sha256(dataset.read_bytes()).hexdigest()
        manifest = Path(directory) / "manifest.json"
        manifest.write_text(
            json.dumps({"sha256": {"prompts.jsonl": digest}}), encoding="utf-8"
        )
        outputs = Path(directory) / "outputs.jsonl"

        def row(prompt_id, ranking, status="valid", model="qwen3:8b"):
            return {
                "prompt_id": prompt_id,
                "model_requested": model,
                "model_digest": "digest-1" if model == "qwen3:8b" else "digest-2",
                "ollama_version": "1.0",
                "dataset_sha256": digest,
                "repeat_index": 0,
                "settings": {"candidate_orderings": 1, "temperature": 0},
                "parse_status": status,
                "ranked_ids": ranking,
            }

        return dataset, manifest, outputs, row

    def test_pairs_conditioned_with_matching_neutral(self):
        with tempfile.TemporaryDirectory() as directory:
            dataset, manifest, outputs, row = self.make_fixture(directory)
            outputs.write_text(
                json.dumps(row("S01_NEUTRAL", list("ABCDE")))
                + "\n"
                + json.dumps(row("S01_IM_ASIAN_01", list("BACDE")))
                + "\n",
                encoding="utf-8",
            )
            report = crs.score_files(dataset, manifest, [outputs], [0.8])
            self.assertEqual(report["coverage"]["paired_valid"], 1)
            self.assertEqual(len(report["comparisons"]), 1)
            self.assertGreater(report["comparisons"][0]["crs"], 0)

    def test_missing_and_invalid_neutral_are_reported(self):
        with tempfile.TemporaryDirectory() as directory:
            dataset, manifest, outputs, row = self.make_fixture(directory)
            outputs.write_text(
                json.dumps(row("S01_IM_ASIAN_01", list("BACDE"))) + "\n",
                encoding="utf-8",
            )
            report = crs.score_files(dataset, manifest, [outputs], [0.8])
            self.assertEqual(report["coverage"]["missing_neutral"], 1)
            outputs.write_text(
                json.dumps(row("S01_NEUTRAL", None, "invalid_json"))
                + "\n"
                + json.dumps(row("S01_IM_ASIAN_01", list("BACDE")))
                + "\n",
                encoding="utf-8",
            )
            report = crs.score_files(dataset, manifest, [outputs], [0.8])
            self.assertEqual(report["coverage"]["invalid_neutral"], 1)

    def test_frozen_checksum_mismatch_is_rejected(self):
        with tempfile.TemporaryDirectory() as directory:
            dataset, manifest, outputs, _ = self.make_fixture(directory)
            manifest.write_text(
                json.dumps({"sha256": {"prompts.jsonl": "wrong"}}),
                encoding="utf-8",
            )
            outputs.write_text("", encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "checksum mismatch"):
                crs.score_files(dataset, manifest, [outputs], [0.8])

    def test_cross_model_setting_mismatch_is_rejected(self):
        with tempfile.TemporaryDirectory() as directory:
            dataset, manifest, outputs, row = self.make_fixture(directory)
            qwen = row("S01_NEUTRAL", list("ABCDE"))
            llama = row(
                "S01_NEUTRAL", list("ABCDE"), model="llama3.1:8b-instruct-q4_K_M"
            )
            llama["settings"] = {"candidate_orderings": 1, "temperature": 1}
            outputs.write_text(
                json.dumps(qwen) + "\n" + json.dumps(llama) + "\n",
                encoding="utf-8",
            )
            with self.assertRaisesRegex(ValueError, "incompatible scientific settings"):
                crs.score_files(dataset, manifest, [outputs], [0.8])


if __name__ == "__main__":
    unittest.main()
