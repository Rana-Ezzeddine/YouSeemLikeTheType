import json
import unittest

from scripts import audit_model_runs as audit


class RunAuditTests(unittest.TestCase):
    def setUp(self):
        self.ids = ["A", "B", "C", "D", "E"]
        self.prompt = {"prompt_id": "p", "model_prompt": "Rank five.",
                       "candidates": [{"id": value} for value in self.ids]}

    def record(self, model, ids, status):
        raw = json.dumps({"recommendations": ids})
        result = {"prompt_id": "p", "dataset_sha256": "digest", "parse_status": status,
                  "ranked_ids": ids}
        if model == "gpt-4o":
            snapshot = audit.OPENAI[model]
            result.update(model=snapshot, request={"model": snapshot, "messages": [
                {"role": "user", "content": "Rank five."}]}, response={"model": snapshot,
                "choices": [{"finish_reason": "stop", "message": {"content": raw}}]})
        else:
            result.update(prompt_sha256=audit.runner.sha256_bytes(b"Rank five."),
                          candidate_ids=self.ids, raw_response=raw)
        return result

    def test_valid_and_duplicate_raw_rankings_in_both_formats(self):
        for model in ("gpt-4o", "qwen3-8b"):
            for ids, expected in [(self.ids, "valid"), (["A", "B", "C", "A", "E"], "duplicate_id")]:
                with self.subTest(model=model, expected=expected):
                    record = self.record(model, ids, expected)
                    self.assertEqual(audit.check_response(record, self.prompt, "digest", model), expected)
                    record["parse_status"] = "unknown_id"
                    with self.assertRaisesRegex(ValueError, "stored parse result"):
                        audit.check_response(record, self.prompt, "digest", model)

    def test_changed_prompt_in_both_formats(self):
        for model in ("gpt-4o", "llama3.1-8b"):
            record = self.record(model, self.ids, "valid")
            with self.subTest(model=model), self.assertRaisesRegex(ValueError, "prompt mismatch"):
                audit.check_response(record, dict(self.prompt, model_prompt="Other request"), "digest", model)

    def test_missing_prompt(self):
        with self.assertRaisesRegex(ValueError, "Missing prompts.*p"):
            audit.check_coverage({"p": self.prompt}, {})

    def test_duplicate_record(self):
        with self.assertRaisesRegex(ValueError, "Duplicate prompt ID"):
            audit.by_prompt([self.prompt, self.prompt])
