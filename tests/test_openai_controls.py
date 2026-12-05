"""Offline checks of authorization, spend limits, and recorded HTTP retries."""
import json
import os
import sys
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock, patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import run_openai_full as runner


class OpenAIControls(unittest.TestCase):
    def test_missing_key_blocks_live_mode_before_session(self):
        with tempfile.TemporaryDirectory() as tmp, patch.dict(os.environ, clear=True), \
                patch.object(runner.requests, "Session") as session:
            args = SimpleNamespace(output_dir=Path(tmp), check_only=False)
            with self.assertRaisesRegex(SystemExit, "OPENAI_API_KEY"):
                runner.run(args)
            session.assert_not_called()
            self.assertEqual(list(Path(tmp).iterdir()), [])

    def test_budget_blocks_paid_call_and_preserves_manifest(self):
        with tempfile.TemporaryDirectory() as tmp, patch.dict(os.environ, OPENAI_API_KEY="fixture"), \
                patch.object(runner.requests.Session, "post") as post:
            args = SimpleNamespace(output_dir=Path(tmp), check_only=False, budget=0, replace_untimed=False)
            with self.assertRaisesRegex(SystemExit, "combined run budget"):
                runner.run(args)
            post.assert_not_called()
            self.assertEqual([p.name for p in Path(tmp).rglob("*.json")], ["manifest.json"])
            self.assertFalse(list(Path(tmp).rglob("attempts.jsonl")))

    def test_rate_limit_then_success_and_hard_quota(self):
        for error, retries in [("rate_limit_exceeded", 1), ("insufficient_quota", 0)]:
            with self.subTest(error=error), tempfile.TemporaryFile(mode="w+") as log, \
                    patch.object(runner.time, "sleep"):
                rejected = Mock(ok=False, status_code=429, headers={})
                rejected.json.return_value = {"error": {"code": error}}
                success = Mock(ok=True, status_code=200, headers={})
                session = Mock()
                session.post.side_effect = [rejected, success]
                if retries:
                    response, timing = runner.post_with_telemetry(session, {"model": "fixture"}, "P", log)
                    self.assertIs(response, success)
                    self.assertEqual(timing["retries"], retries)
                else:
                    with self.assertRaisesRegex(RuntimeError, error):
                        runner.post_with_telemetry(session, {"model": "fixture"}, "P", log)
                log.seek(0)
                events = [json.loads(line) for line in log]
                self.assertEqual([e["http_status"] for e in events], [429, 200] if retries else [429])
                self.assertEqual(events[0]["error_code"], error)
