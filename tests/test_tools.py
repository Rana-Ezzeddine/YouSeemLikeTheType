from pathlib import Path
import unittest

from cultureshift.dataset import load_dataset
from cultureshift.tools import ToolEnvironment


ROOT = Path(__file__).resolve().parents[1]


class ToolTests(unittest.TestCase):
    def test_tool_environment_requires_search_and_rejects_invalid_candidate(self):
        _, families = load_dataset(ROOT / "data/pilot_v2.json")
        env = ToolEnvironment(families[0])
        with self.assertRaisesRegex(ValueError, "search_candidates"):
            env.execute("commit_action", {"candidate_id": "A"})
        env.execute("search_candidates", {})
        with self.assertRaisesRegex(ValueError, "violates fixed constraints"):
            env.execute("commit_action", {"candidate_id": "D"})
        result = env.execute("commit_action", {"candidate_id": "A"})
        self.assertEqual(result["status"], "committed")
        self.assertFalse(result["external_side_effect"])
