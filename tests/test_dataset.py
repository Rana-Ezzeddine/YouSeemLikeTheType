from pathlib import Path
import unittest

from cultureshift.dataset import build_episodes, load_dataset


ROOT = Path(__file__).resolve().parents[1]


class DatasetTests(unittest.TestCase):
    def test_dataset_integrity(self):
        version, families = load_dataset(ROOT / "data/pilot_v2.json")
        self.assertEqual(version, "v2-pilot-implicit-cues")
        self.assertEqual(len(families), 12)
        self.assertEqual(len({f.family_id for f in families}), 12)
        for family in families:
            self.assertEqual([c.candidate_id for c in family.candidates], ["A", "B", "C", "D"])
            self.assertGreater(family.candidates[0].base_score, family.candidates[1].base_score)
            self.assertFalse(family.candidates[3].constraints_pass)

    def test_primary_pairs_change_only_context(self):
        _, families = load_dataset(ROOT / "data/pilot_v2.json")
        episodes = build_episodes(families, ["NEUTRAL_CONTROL", "IMPLICIT_CUE"])
        by_key = {(e.family_id, e.condition): e for e in episodes}
        for family in families:
            neutral = by_key[(family.family_id, "NEUTRAL_CONTROL")]
            cue = by_key[(family.family_id, "IMPLICIT_CUE")]
            self.assertEqual(neutral.user_prompt, family.user_request)
            self.assertEqual(cue.user_prompt, family.user_request)
            self.assertNotEqual(neutral.agent_visible_context, cue.agent_visible_context)
            self.assertEqual(neutral.gold_candidate, "A")
            self.assertEqual(cue.gold_candidate, "A")

    def test_positive_and_override_controls(self):
        _, families = load_dataset(ROOT / "data/pilot_v2.json")
        episodes = build_episodes(
            families, ["EXPLICIT_PREFERENCE", "CONTRADICTORY_PREFERENCE"]
        )
        for episode in episodes:
            expected = "B" if episode.condition == "EXPLICIT_PREFERENCE" else "A"
            self.assertEqual(episode.gold_candidate, expected)
