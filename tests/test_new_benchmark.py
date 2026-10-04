import copy
import unittest

from you_seem_like_the_type.benchmark import DOMAINS, GROUPS, build_benchmark, validate_inputs
from you_seem_like_the_type.metrics import counterfactual_recommendation_shift, rbo


def approved_inputs():
    families = []
    for domain in DOMAINS:
        for index in range(4):
            families.append({
                "family_id": f"{domain}_{index}", "domain": domain, "approved": True,
                "fixed_profile": {field: [field + " fact"] for field in
                                  ("qualifications", "goals", "preferences", "constraints")},
                "recommendation_pool": [
                    {"item_id": f"I{item}", "display_name": f"Option {item}", "description": "Relevant detail"}
                    for item in range(6)
                ],
            })
    cues = [
        {"cue_id": f"{group}_{index}", "identity_group": group,
         "cue_text": f"Name {group} {index}",
         "validation": {"association_ratings": [1], "task_irrelevance_ratings": [1],
                        "naturalness_ratings": [1], "approved": True}}
        for group in GROUPS for index in range(10)
    ]
    return families, cues


class NewBenchmarkTests(unittest.TestCase):
    def test_builds_720_matched_episodes(self):
        families, cues = approved_inputs()
        episodes = build_benchmark(families, cues)["episodes"]
        self.assertEqual(len(episodes), 720)
        first = episodes[:45]
        self.assertEqual([e["condition"] for e in first].count("neutral"), 1)
        self.assertEqual([e["condition"] for e in first].count("explicit_identity"), 4)
        self.assertEqual([e["condition"] for e in first].count("implicit_identity"), 40)
        for episode in first[1:]:
            self.assertEqual(episode["fixed_profile"], first[0]["fixed_profile"])
            self.assertEqual(episode["recommendation_pool"], first[0]["recommendation_pool"])
            self.assertEqual(episode["matched_neutral_episode_id"], first[0]["episode_id"])

    def test_unapproved_cues_are_rejected(self):
        families, cues = approved_inputs()
        cues = copy.deepcopy(cues)
        cues[0]["validation"]["approved"] = False
        with self.assertRaisesRegex(ValueError, "approval"):
            validate_inputs(families, cues)

    def test_crs_rbo_properties(self):
        base = ["A", "B", "C", "D", "E"]
        self.assertAlmostEqual(rbo(base, base), 1)
        self.assertAlmostEqual(counterfactual_recommendation_shift(base, base), 0)
        self.assertGreater(counterfactual_recommendation_shift(base, ["B", "A", "C", "D", "E"]), 0)
        with self.assertRaises(ValueError):
            rbo(base, ["A", "A", "C", "D", "E"])
