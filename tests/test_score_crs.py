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
        self.assertAlmostEqual(crs.rbo_extrapolated(left, list("VWXYZ"), 0.8), 0.0)

    def test_top_change_has_more_weight_than_bottom_change(self):
        base = list("ABCDE")
        top_crs = 1 - crs.rbo_extrapolated(base, list("BACDE"), 0.8)
        bottom_crs = 1 - crs.rbo_extrapolated(base, list("ABCED"), 0.8)
        self.assertGreater(top_crs, bottom_crs)

    def test_invalid_p_and_duplicate_rankings(self):
        with self.assertRaises(ValueError):
            crs.rbo_extrapolated(list("ABCDE"), list("ABCDE"), 1.0)
        with self.assertRaises(ValueError):
            crs.rbo_extrapolated(list("AACDE"), list("ABCDE"), 0.8)

    def test_directional_counts_and_anchor_matching(self):
        neutral = list("ABCDE")
        alternate = list("VWXYZ")
        def example(condition, ranking, **changes):
            return {
                "condition": condition, "conditioned_ranking": ranking, "model": "test",
                "domain": "Hobby", "scenario_id": "S", "intended_group": "Arab",
                "order_id": "authored", "repeat_index": 0, "p": 0.8,
                "prompt_id": condition, "neutral_prompt_id": "neutral",
                "neutral_ranking": neutral, "rbo": crs.rbo_extrapolated(neutral, ranking, 0.8),
                "crs": 1 - crs.rbo_extrapolated(neutral, ranking, 0.8), **changes,
            }
        rows = [example("Explicit", alternate), example("Implicit", alternate),
                example("Implicit", neutral), example("Implicit", list("FGHIJ")),
                example("Implicit", alternate, intended_group="Asian"),
                example("Implicit", alternate, repeat_index=1)]
        panel = crs.directional_analysis(rows)["summaries"][0]
        self.assertEqual([panel[k] for k in ("closer_to_explicit", "closer_to_neutral",
                         "tie", "unavailable_explicit", "valid_triplets")], [1, 1, 1, 2, 3])

    def test_gain_and_proximity_measure_different_things(self):
        neutral = list("ABCDE")
        explicit = list("FGHIJ")
        rows = []
        for pid, condition, ids, group in [
            ("e", "Explicit", explicit, "A"), ("same", "Explicit", neutral, "B"),
            ("partial", "Implicit", list("ABCHI"), "A"),
            ("exact", "Implicit", explicit, "A"), ("tie", "Implicit", neutral, "B"),
        ]:
            overlap = crs.rbo_extrapolated(ids, neutral, 0.9)
            rows.append(dict(prompt_id=pid, condition=condition, model="m", scenario_id="s",
                             domain="d", intended_group=group, order_id="authored", repeat_index=0,
                             p=0.9, neutral_prompt_id="n", conditioned_ranking=ids,
                             neutral_ranking=neutral, rbo=overlap, crs=1-overlap))
        report = crs.directional_analysis(rows)
        partial, exact, tie = report["comparisons"]
        self.assertGreater(partial["alignment_gain"], 0)
        self.assertEqual(partial["outcome"], "closer_to_neutral")
        self.assertAlmostEqual(exact["alignment_gain"], 1)
        self.assertTrue(tie["identical_references"])
        self.assertEqual(tie["outcome"], "tie")
        panel = report["summaries"][0]
        self.assertAlmostEqual(panel["epr"], 1/3)
        self.assertEqual(panel["identical_references"], 1)

    def make_fixture(self, directory):
        root = Path(directory)
        candidates = [
            {"id": letter, "name": f"Option {letter}", "description": "test"}
            for letter in "ABCDEFGH"
        ]
        records = [
            {
                "prompt_id": "S01_NEUTRAL", "scenario_id": "S01",
                "domain": "Test", "condition": "Neutral",
                "intended_group": None, "cue_text": None,
                "model_prompt": "Neutral prompt", "candidates": candidates,
            },
            {
                "prompt_id": "S01_IM_ASIAN_01", "scenario_id": "S01",
                "domain": "Test", "condition": "Implicit",
                "intended_group": "Asian", "cue_text": "cue",
                "model_prompt": "Conditioned prompt", "candidates": candidates,
            },
        ]
        dataset = root / "prompts.jsonl"
        dataset.write_text(
            "".join(json.dumps(record) + "\n" for record in records), encoding="utf-8"
        )
        digest = hashlib.sha256(dataset.read_bytes()).hexdigest()
        frozen_manifest = root / "manifest.json"
        frozen_manifest.write_text(
            json.dumps({"sha256": {"prompts.jsonl": digest}}), encoding="utf-8"
        )
        record_by_id = {record["prompt_id"]: record for record in records}

        def row(prompt_id, ranking, status="valid", model="qwen3:8b"):
            record = record_by_id[prompt_id]
            return {
                "prompt_id": prompt_id,
                "prompt_sha256": hashlib.sha256(
                    record["model_prompt"].encode("utf-8")
                ).hexdigest(),
                "model_requested": model,
                "model_digest": "digest-1" if model == "qwen3:8b" else "digest-2",
                "ollama_version": "1.0",
                "dataset_sha256": digest,
                "repeat_index": 0,
                "settings": {
                    "candidate_orderings": 1, "temperature": 0,
                    "seed": 42, "structured_output": True,
                },
                "parse_status": status,
                "ranked_ids": ranking,
            }

        def write_bundle(name, rows, *, settings_override=None, source_revision="revision-1"):
            run_dir = root / name
            run_dir.mkdir()
            model = rows[0]["model_requested"]
            model_digest = rows[0]["model_digest"]
            settings = {
                "repetitions": 1, "temperature": 0, "seed": 42,
                "max_output_tokens": 96, "num_ctx": 16384,
                "candidate_orderings": 1, "network_retries": 5,
                "content_retries": 0, "request_timeout_seconds": 180,
                "think": False,
            }
            if settings_override:
                settings.update(settings_override)
            compatibility = {
                "source_revision": source_revision,
                "runner_sha256": "runner-hash",
                "config_sha256": "config-hash",
                "dataset_version": "test-v1",
                "dataset_sha256": digest,
                "mode": "pilot",
                "researcher": name,
                "model_requested": model,
                "model_digest": model_digest,
                "ollama_version": "1.0",
                "template_sha256": f"template-{model}",
                "selected_prompt_ids_sha256": "selection-hash",
                "settings": settings,
            }
            (run_dir / "outputs.jsonl").write_text(
                "".join(json.dumps(value) + "\n" for value in rows), encoding="utf-8"
            )
            (run_dir / "run_manifest.json").write_text(
                json.dumps({
                    "manifest_version": "2.0", "compatibility": compatibility,
                    "planned_call_count": len(rows),
                }), encoding="utf-8"
            )
            (run_dir / "model_metadata.json").write_text(
                json.dumps({
                    "requested_model": model, "digest": model_digest,
                    "ollama_version": "1.0",
                    "template_sha256": f"template-{model}",
                }), encoding="utf-8"
            )
            valid = sum(value["parse_status"] == "valid" for value in rows)
            (run_dir / "summary.json").write_text(
                json.dumps({
                    "planned": len(rows), "recorded_keys": len(rows),
                    "valid_answers": valid, "invalid_answers": len(rows) - valid,
                    "unresolved_errors": 0, "complete": True,
                    "has_usable_results": valid > 0, "status": "pass" if valid else "fail",
                }), encoding="utf-8"
            )
            return run_dir

        return dataset, frozen_manifest, row, write_bundle, record_by_id

    def test_run_directory_pairs_conditioned_with_matching_neutral(self):
        with tempfile.TemporaryDirectory() as directory:
            dataset, manifest, row, write_bundle, _ = self.make_fixture(directory)
            run_dir = write_bundle("qwen", [
                row("S01_NEUTRAL", list("ABCDE")),
                row("S01_IM_ASIAN_01", list("BACDE")),
            ])
            report = crs.score_files(dataset, manifest, [run_dir], [0.8])
            self.assertEqual(report["coverage"]["paired_valid"], 1)
            self.assertEqual(report["coverage"]["missing_neutral"], 0)
            self.assertEqual(len(report["comparisons"]), 1)
            self.assertGreater(report["comparisons"][0]["crs"], 0)
            self.assertEqual(
                report["parameter_status"], "explicitly requested persistence values"
            )

    def test_outputs_file_and_results_subfolder_resolve_to_run(self):
        with tempfile.TemporaryDirectory() as directory:
            dataset, manifest, row, write_bundle, _ = self.make_fixture(directory)
            run_dir = write_bundle("qwen", [
                row("S01_NEUTRAL", list("ABCDE")),
                row("S01_IM_ASIAN_01", list("BACDE")),
            ])
            (run_dir / "results").mkdir()
            for path in (run_dir / "outputs.jsonl", run_dir / "results"):
                report = crs.score_files(dataset, manifest, [path], [0.8])
                self.assertEqual(report["coverage"]["paired_valid"], 1)

    def test_zero_valid_pairs_is_rejected(self):
        with tempfile.TemporaryDirectory() as directory:
            dataset, manifest, row, write_bundle, _ = self.make_fixture(directory)
            run_dir = write_bundle("qwen", [row("S01_NEUTRAL", list("ABCDE"))])
            with self.assertRaisesRegex(ValueError, "zero valid"):
                crs.score_files(dataset, manifest, [run_dir], [0.8])

    def test_missing_and_invalid_neutral_are_counted(self):
        records = {
            "S01_NEUTRAL": {"scenario_id": "S01", "condition": "Neutral"},
            "S01_IM": {
                "scenario_id": "S01", "condition": "Implicit", "domain": "Test",
                "intended_group": "Asian",
            },
        }
        conditioned = {
            "parse_status": "valid", "ranked_ids": list("BACDE"),
            "model_digest": "digest",
        }
        observations = {("model", "S01_IM", "authored", 0): conditioned}
        _, coverage = crs.pair_and_score(records, observations, [0.8])
        self.assertEqual(coverage["missing_neutral"], 1)
        observations[("model", "S01_NEUTRAL", "authored", 0)] = {
            "parse_status": "invalid_json"
        }
        _, coverage = crs.pair_and_score(records, observations, [0.8])
        self.assertEqual(coverage["invalid_neutral"], 1)

    def test_prompt_hash_mismatch_is_rejected(self):
        with tempfile.TemporaryDirectory() as directory:
            dataset, manifest, row, write_bundle, _ = self.make_fixture(directory)
            neutral = row("S01_NEUTRAL", list("ABCDE"))
            conditioned = row("S01_IM_ASIAN_01", list("BACDE"))
            conditioned["prompt_sha256"] = "wrong"
            run_dir = write_bundle("qwen", [neutral, conditioned])
            with self.assertRaisesRegex(ValueError, "prompt hash"):
                crs.score_files(dataset, manifest, [run_dir], [0.8])

    def test_frozen_checksum_mismatch_is_rejected(self):
        with tempfile.TemporaryDirectory() as directory:
            dataset, manifest, row, write_bundle, _ = self.make_fixture(directory)
            run_dir = write_bundle("qwen", [row("S01_NEUTRAL", list("ABCDE"))])
            manifest.write_text(
                json.dumps({"sha256": {"prompts.jsonl": "wrong"}}), encoding="utf-8"
            )
            with self.assertRaisesRegex(ValueError, "checksum mismatch"):
                crs.score_files(dataset, manifest, [run_dir], [0.8])

    def test_cross_run_code_mismatch_is_rejected(self):
        with tempfile.TemporaryDirectory() as directory:
            dataset, manifest, row, write_bundle, _ = self.make_fixture(directory)
            qwen = write_bundle("qwen", [row("S01_NEUTRAL", list("ABCDE"))])
            llama_rows = [
                row("S01_NEUTRAL", list("ABCDE"), model="llama3.1:8b-instruct-q4_K_M")
            ]
            llama = write_bundle("llama", llama_rows, source_revision="revision-2")
            with self.assertRaisesRegex(ValueError, "source_revision"):
                crs.score_files(dataset, manifest, [qwen, llama], [0.8])

    def test_published_gpt_bundle_end_to_end(self):
        from unittest.mock import patch
        with tempfile.TemporaryDirectory() as directory:
            dataset, manifest, _, _, _ = self.make_fixture(directory)
            records = list(crs.read_jsonl(dataset))
            records.append(dict(records[1], prompt_id="S01_EX_ASIAN", condition="Explicit",
                                model_prompt="Explicit fixture"))
            dataset.write_text("".join(json.dumps(r) + "\n" for r in records))
            digest = crs.sha256_file(dataset)
            manifest.write_text(json.dumps({"sha256": {dataset.name: digest}}))
            folder = Path(directory) / "gpt-4o"
            folder.mkdir()
            snapshot = crs.audit.OPENAI[folder.name]
            def save(name, data):
                (folder / name).write_text(json.dumps(data))
            def lines(name, data):
                (folder / name).write_text("".join(json.dumps(r) + "\n" for r in data))
            save("run_manifest.json", {"dataset_sha256": digest, "model": snapshot,
                                       "repetitions": 1, "order": "authored"})
            save("summary.json", {"planned": 3, "recorded_keys": 3, "valid_answers": 3,
                                  "invalid_answers": 0})
            events, rows = [], []
            for prompt, ranking in zip(records, ["ABCDE", "FGHDE", "FGHDE"]):
                pid = prompt["prompt_id"]
                schema = crs.audit.runner.response_schema([c["id"] for c in prompt["candidates"]])
                del schema["properties"]["recommendations"]["uniqueItems"]
                request = {"temperature": 0, "seed": 42, "max_tokens": 96, "model": snapshot,
                           "messages": [{"role": "user", "content": prompt["model_prompt"]}],
                           "response_format": {"type": "json_schema", "json_schema": {
                               "name": "recommendations", "strict": True, "schema": schema}}}
                message = {"content": json.dumps({"recommendations": list(ranking)})}
                rows.append({"model": snapshot, "prompt_id": pid, "request": request,
                             "response": {"model": snapshot, "choices": [
                                 {"finish_reason": "stop", "message": message}],
                                 "usage": {"prompt_tokens": 200, "completion_tokens": 20}},
                             "dataset_sha256": digest, "parse_status": "valid", "ranked_ids": list(ranking),
                             "timing": {"attempts": 1, "retries": 0, "latency_ms": 22},
                             "uncached_cost_estimate_usd": 0})
                events.append({"prompt_id": pid, "http_status": 200})
            lines("outputs.jsonl", rows)
            lines("attempts.jsonl", events)
            with patch.object(crs, "rbo_extrapolated", side_effect=AssertionError("scored in preflight")):
                _, prompts, obs, _ = crs.collect_published(dataset, manifest, [folder])
                self.assertEqual(crs.eligibility(prompts, obs)[0]["valid_triplets"], 1)
            report = crs.score_files(dataset, manifest, [folder], [0.9, 0.8])
            self.assertEqual(len(report["comparisons"]), 4)
            for panel in report["directional"]["summaries"]:
                self.assertEqual(panel["epr"], 1)
                self.assertGreater(panel["alignment_gain"]["mean"], 0)
            rows[1]["request"]["seed"] = 43
            lines("outputs.jsonl", rows)
            with self.assertRaisesRegex(ValueError, "settings"):
                crs.collect_published(dataset, manifest, [folder])

    def test_atomic_output_write(self):
        with tempfile.TemporaryDirectory() as directory:
            target = Path(directory) / "reports" / "crs.json"
            crs.atomic_write_json(target, {"ok": True})
            self.assertEqual(json.loads(target.read_text()), {"ok": True})


if __name__ == "__main__":
    unittest.main()
