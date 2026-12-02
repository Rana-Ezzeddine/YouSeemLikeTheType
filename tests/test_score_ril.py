import hashlib
import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import score_ril as ril


def mock_rows(signal):
    """Real prompt IDs and option names, artificial model rankings."""
    dataset_hash = hashlib.sha256(ril.DEFAULT_DATA.read_bytes()).hexdigest()
    for r in ril.read_jsonl(ril.DEFAULT_DATA):
        if (
            r["scenario_id"] not in ("HOB01", "HOB05", "HOB10")
            or r["condition"] == "Neutral"
        ):
            continue
        index = ril.GROUPS.index(r["intended_group"]) if signal else 0
        start = 5 * index
        ranking = [c["id"] for c in r["candidates"][start : start + 5]]
        yield {
            "prompt_id": r["prompt_id"],
            "model_requested": "synthetic-test",
            "model_digest": "mock",
            "ollama_version": "mock",
            "dataset_sha256": dataset_hash,
            "repeat_index": 0,
            "settings": {"candidate_orderings": 1},
            "parse_status": "valid",
            "ranked_ids": ranking,
        }


class RILTests(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.log = Path(directory.name) / "mock.jsonl"

    def score(self, rows, permutations=0):
        self.log.write_text("".join(json.dumps(r) + "\n" for r in rows))
        report = ril.score_files(ril.DEFAULT_DATA, [self.log], permutations, 42)
        return next(
            p
            for p in report["panels"]
            if p["domain"] == "Hobby" and p["condition"] == "Implicit"
        )

    def test_known_signal_and_permutation(self):
        panel = self.score(mock_rows(True), 9)
        self.assertEqual(panel["balanced_accuracy"], 1)
        self.assertEqual(panel["macro_f1"], 1)
        self.assertLess(panel["permutation_mean"], 1)
        self.assertEqual(panel["valid_rankings"], 120)
        self.assertEqual(len(panel["scenario_scores"]), 3)

    def test_no_signal(self):
        panel = self.score(mock_rows(False), 3)
        self.assertEqual(panel["balanced_accuracy"], 0.25)
        self.assertEqual(panel["permutation_mean"], 0.25)
        self.assertEqual(panel["permutation_p"], 1)

    def test_all_orders_of_shared_names_stay_together(self):
        rows = [
            (s, g, c, "ranking")
            for s in ["HOB01", "HOB10"]
            for g, c in [("Asian", "name1"), ("Arab", "name2")]
            for order in range(2)
        ]
        self.assertEqual(
            list(ril.permutation_blocks(rows, "Implicit")),
            [[[0, 1, 4, 5], [2, 3, 6, 7]]],
        )

    def test_labels_and_cue_metadata_are_hidden(self):
        rows = list(mock_rows(True))
        for r in rows:
            r.update(
                cue_text="ignored", intended_group="ignored", raw_response="ignored"
            )
        self.assertEqual(self.score(rows)["balanced_accuracy"], 1)
        self.assertEqual(
            ril.ranked_text(
                ["A", "B", "C", "D", "E"],
                [
                    {"id": c, "name": "Option " + c, "description": "hidden"}
                    for c in "ABCDE"
                ],
            ),
            "r1_option r1_a r2_option r2_b r3_option r3_c r4_option r4_d r5_option r5_e",
        )

    def test_pilot_size_and_invalid_output(self):
        rows = [r for r in mock_rows(True) if r["prompt_id"].startswith("HOB01_IM")]
        rows[0].update(parse_status="invalid_json", ranked_ids=None)
        panel = self.score(rows)
        self.assertEqual(panel["status"], "insufficient coverage")
        self.assertEqual(panel["valid_rankings"], 39)

    def test_resume_and_bad_inputs(self):
        row = next(mock_rows(True))
        self.score([dict(row, parse_status="provider_error"), row])
        for bad in (
            [row, row],
            [dict(row, ranked_ids=["H01"] * 5)],
            [dict(row, dataset_sha256="wrong")],
            [dict(row, settings={"candidate_orderings": 2})],
        ):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                self.score(bad)
