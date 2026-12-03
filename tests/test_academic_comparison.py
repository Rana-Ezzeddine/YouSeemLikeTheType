"""Paired comparisons preserve pairing and the original metric weighting."""

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from compare_academic_v2 import paired_bootstrap


class ComparisonTest(unittest.TestCase):
    def setUp(self):
        self.records, self.parents, self.old, self.new = {}, {}, {}, {}
        for i in range(10):
            for group in ["a", "b"]:
                old = f"{i}_{group}"
                new = old + "_F2"
                self.parents[new] = old
                self.records[new] = {"scenario_id": str(i), "intended_group": group}
                self.old[old] = 0
                self.new[new] = 100 if group == "a" else 0
        # A missing baseline response excludes only that matched slot.
        del self.old["0_b"]

    def test_unequal_denominators(self):
        def score(metric):
            return paired_bootstrap(
                self.old, self.new, self.parents, self.records, metric
            )

        self.assertEqual(score("epr_pct")[0], 19)
        self.assertAlmostEqual(score("epr_pct")[1], 1000 / 19)
        self.assertAlmostEqual(score("alignment_gain")[1], 55)
        self.assertAlmostEqual(score("ril_pct")[1], 50)

    def test_identical_pairs(self):
        self.new = dict.fromkeys(self.new, 0)
        self.assertEqual(
            paired_bootstrap(self.old, self.new, self.parents, self.records, "epr_pct"),
            (19, 0, 0, 0),
        )


if __name__ == "__main__":
    unittest.main()
