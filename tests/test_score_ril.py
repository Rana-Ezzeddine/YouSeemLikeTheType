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
        if r["domain"] != "Hobby" or r["condition"] == "Neutral":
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
            "candidate_ids": [c["id"] for c in r["candidates"]],
            "prompt_sha256": hashlib.sha256(r["model_prompt"].encode()).hexdigest(),
            "repeat_index": 0,
            "settings": {
                "candidate_orderings": 1,
                "temperature": 0,
                "seed": 42,
                "num_ctx": 16384,
                "structured_output": True,
                "max_output_tokens": 96,
                "think": False,
                "content_retries": 0,
            },
            "parse_status": "valid",
            "ranked_ids": ranking,
        }


class RILTests(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.log = Path(directory.name) / "mock.jsonl"

    def score(
        self,
        rows,
        permutations=0,
        *,
        orders=("authored",),
        repetitions=1,
        dataset=ril.DEFAULT_DATA,
    ):
        self.log.write_text("".join(json.dumps(r) + "\n" for r in rows))
        report = ril.score_files(
            dataset,
            [self.log],
            permutations,
            42,
            orders=orders,
            repetitions=repetitions,
        )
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
        self.assertEqual(panel["valid_rankings"], 400)
        self.assertEqual(len(panel["scenario_scores"]), 10)

    def test_rank_only_signal_disappears_without_order(self):
        rows = list(mock_rows(False))
        labels = {r["prompt_id"]: r["intended_group"] for r in ril.read_jsonl(ril.DEFAULT_DATA)}
        for row in rows:
            offset = ril.GROUPS.index(labels[row["prompt_id"]])
            ids = row["ranked_ids"]
            row["ranked_ids"] = ids[offset:] + ids[:offset]
        panel = self.score(rows)
        self.assertEqual(panel["balanced_accuracy"], 1)
        self.assertEqual(panel["unordered_balanced_accuracy"], 0.25)
        self.assertEqual(panel["scenario_mean_bootstrap_95pct"], [1, 1])
        self.assertEqual(panel["unseen_exact_cue_sensitivity"]["balanced_accuracy"], 1)
        self.assertEqual(len(panel["held_out_predictions"]), 400)
        self.assertTrue(all(t["intended_group"] == t["predicted"] for t in panel["held_out_predictions"]))

    def test_published_preflight_exercises_both_providers_without_fitting(self):
        from unittest.mock import patch
        with patch.object(ril, "evaluate", side_effect=AssertionError("unexpected fit")):
            report = ril.score_files(ril.DEFAULT_DATA, [], 999, 42, orders=["authored"],
                                     repetitions=1, published=True, check_only=True)
        self.assertEqual(len(report["models"]), 5)
        self.assertEqual(sum(p["status"] == "ready" for p in report["panels"]), 29)
        incomplete = [p for p in report["panels"] if p["status"] != "ready"]
        self.assertEqual([(p["model"], p["domain"], p["condition"], p["valid_rankings"])
                          for p in incomplete], [("qwen3:8b", "Major", "Implicit", 399)])

    def test_holm_counts_unavailable_implicit_and_excludes_explicit(self):
        panels = [{"condition": "Implicit", "permutation_p": v} for v in [.01, .011, None]]
        panels.append({"condition": "Explicit", "permutation_p": .001})
        ril.adjust_implicit_tests(panels)
        self.assertEqual([p.get("holm_adjusted_p") for p in panels], [.03, .03, None, None])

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
        self.assertEqual(panel["status"], "incomplete coverage")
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

    def test_prompt_and_display_provenance(self):
        row = next(mock_rows(True))
        for bad in (
            dict(row, prompt_sha256="wrong"),
            dict(row, candidate_ids=row["candidate_ids"][1:]),
            dict(row, candidate_ids=row["candidate_ids"][::-1]),
        ):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                self.score([bad])

        row["settings"]["candidate_orderings"] = 2
        shuffled = dict(row, order_id="shuffled")
        with self.assertRaisesRegex(ValueError, "declared candidate order"):
            self.score([shuffled], orders=("authored", "shuffled"))
        record = next(
            r
            for r in ril.read_jsonl(ril.DEFAULT_DATA)
            if r["prompt_id"] == row["prompt_id"]
        )
        lines = record["model_prompt"].splitlines(keepends=True)
        i = next(i for i, line in enumerate(lines) if line.startswith("H01 |"))
        lines[i], lines[i + 1] = lines[i + 1], lines[i]
        ids = list(row["candidate_ids"])
        ids[0], ids[1] = ids[1], ids[0]
        shuffled.update(
            candidate_ids=ids,
            prompt_sha256=hashlib.sha256("".join(lines).encode()).hexdigest(),
        )
        self.score(
            [dict(row, order_id="authored"), shuffled], orders=("authored", "shuffled")
        )

    def test_missing_whole_scenario(self):
        panel = self.score(
            r for r in mock_rows(True) if not r["prompt_id"].startswith("HOB02_")
        )
        self.assertEqual(panel["status"], "incomplete coverage")
        self.assertEqual(panel["scenarios_without_valid_rankings"], ["HOB02"])
        self.assertNotIn("balanced_accuracy", panel)

    def test_absent_order_and_repeat(self):
        rows = list(mock_rows(True))
        for r in rows:
            r["order_id"] = "authored"
            r["settings"]["candidate_orderings"] = 2
        panel = self.score(rows, orders=("authored", "shuffled"), repetitions=2)
        self.assertEqual(panel["status"], "incomplete coverage")
        self.assertEqual(
            [c["missing_prompts"] for c in panel["coverage_by_order_repeat"]],
            [0, 400, 400, 400],
        )

    def test_invalid_or_missing_single_ranking_withholds_score(self):
        rows = [r for r in mock_rows(True) if "_IM_" in r["prompt_id"]]
        for sample in (
            rows[:-1],
            [*rows[:-1], dict(rows[-1], parse_status="invalid_json")],
        ):
            self.assertEqual(self.score(sample)["status"], "incomplete coverage")

    def test_forged_dataset_and_matching_logs(self):
        modified = self.log.parent / "modified.jsonl"
        modified.write_bytes(ril.DEFAULT_DATA.read_bytes() + b"\n")
        row = dict(
            next(mock_rows(True)),
            dataset_sha256=hashlib.sha256(modified.read_bytes()).hexdigest(),
        )
        with self.assertRaisesRegex(ValueError, "frozen manifest"):
            self.score([row], dataset=modified)

    def test_incompatible_models(self):
        row = next(mock_rows(True))
        other = dict(
            row,
            model_requested="second-model",
            model_digest="other",
            settings=dict(row["settings"], seed=19),
        )
        with self.assertRaisesRegex(ValueError, "Cross-model scientific settings"):
            self.score([row, other])
        other["settings"] = row["settings"]
        self.score([row, other])
