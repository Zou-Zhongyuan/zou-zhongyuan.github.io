"""Offline cross-checks of the historical study. Fresh execution uses replay.py."""
import math
import tempfile
import unittest
from pathlib import Path

import analyze
import replay


class HistoricalTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.report = analyze.analyze()
        cls.cases = {c["record"]: c for c in cls.report["cases"]}
        cls.raw = {r["record"]: r for r in analyze.read("observations.json")}

    def test_sources_and_hash_gate(self):
        self.assertEqual(len(replay.SOURCES), 12)
        self.assertEqual(set(self.cases), set(replay.ADAPTERS))
        self.assertEqual(len({s["project"] for s in replay.SOURCES}), 11)
        self.assertEqual(len(replay.EXCLUDED), 6)
        for case in replay.SOURCES:
            self.assertLessEqual(case["span"][0], case["guard"])
            self.assertGreaterEqual(case["span"][1], case["guard"])
            for side in ("before", "after"):
                self.assertRegex(case[side]["sha256"], r"^[0-9a-f]{64}$")
                self.assertRegex(case[side]["commit"], r"^[0-9a-f]{40}$")
                self.assertRegex(case[side]["git_blob"], r"^[0-9a-f]{40}$")
        with tempfile.TemporaryDirectory() as cache:
            path = Path(cache) / "unexpected.src"
            path.write_text("unexpected content", encoding="ascii")
            with self.assertRaises(ValueError):
                replay.cached(path, "", replay.CSV_SHA, download=False)

    def test_data_and_suites(self):
        self.assertEqual(self.report["all"]["paired_inputs"], 1014)
        for record, c in self.cases.items():
            lo, hi = c["domain"]
            domain = set(range(lo, hi + 1))
            rows = self.raw[record]["differences"]
            self.assertEqual(len({r["n"] for r in rows}), len(rows))
            for r in rows:
                self.assertIn(r["n"], domain)
                self.assertNotEqual(r["before"], r["after"])
            for plan in c["strategies"].values():
                points = set(plan["inputs"])
                self.assertTrue(points <= domain)
                self.assertEqual(len(points), plan["budget"])
                self.assertEqual(plan["hits"]["observed"], any(r["n"] in points for r in rows))
                # Independent P(no hit) by multiplying conditional draws.
                miss = 1
                for j in range(len(points)):
                    miss *= (len(domain) - len(rows) - j) / (len(domain) - j)
                self.assertAlmostEqual(plan["random_observed"], 1 - miss)

    def test_historical_witnesses(self):
        self.assertEqual(self.raw[38782]["differences"], [
            {"n": 1, "before": {"return": []}, "after": {"return": ["a"]}}
        ])
        self.assertEqual(self.raw[49187]["differences"][0]["after"]["return"], [None, 1])
        self.assertEqual(self.raw[9555]["differences"][0]["before"]["exception"], "IndexError")
        self.assertEqual(self.cases[24133]["differences"]["observed"], [91, 92, 93, 94, 95])
        self.assertEqual(self.cases[41949]["differences"]["exception_bit"], [1])
        self.assertEqual(self.cases[41949]["differences"]["observed"], [0, 1])

    def test_two_non_propagating_guards(self):
        for record in (64687, 62166):
            self.assertEqual(self.cases[record]["differences"]["guard_alone"], [1])
            self.assertFalse(self.raw[record]["differences"])
            self.assertNotIn(1, self.raw[record]["before"]["guard_visits"])
            self.assertEqual(self.raw[record]["before"]["outputs_sha256"],
                             self.raw[record]["after"]["outputs_sha256"])
        self.assertNotIn(1, self.raw[64687]["after"]["guard_visits"])
        self.assertEqual(self.cases[62166]["visits"], [0, 100])

    def test_common_domain_and_oracle(self):
        group = self.report["common"]
        self.assertEqual((group["pairs"], group["projects"], group["paired_inputs"]), (9, 8, 909))
        expected = {"upper": (27, 0), "best": (27, 6), "four": (36, 6), "both": (54, 7),
                    "pre": (9, 6), "post": (9, 4), "pre_neighbors": (25, 8),
                    "post_neighbors": (23, 8), "pre_window": (27, 8), "post_window": (27, 8)}
        for k, (budget, hit) in expected.items():
            row = group["strategies"][k]
            self.assertEqual((row["budget"], row["hits"]["observed"]), (budget, hit))
        self.assertEqual(group["strategies"]["pre_window"]["hits"]["exception_bit"], 2)
        self.assertEqual(group["strategies"]["pre_window"]["macro_observed_rate"], 7 / 8)

    def test_pre_fix_probes_are_independent_of_post_fix_threshold(self):
        for c in self.cases.values():
            lo, hi = c["domain"]
            for post in (0, 1, 50, 100):
                altered = analyze.strategies(lo, hi, c["thresholds"][0], post)
                for strategy in ("pre", "pre_neighbors", "pre_window"):
                    self.assertEqual(altered[strategy], c["strategies"][strategy]["inputs"])

    def test_shared_triple_distribution(self):
        summary = self.report["shared_triples"]
        self.assertEqual(summary["total"], math.comb(101, 3))
        self.assertEqual(summary["best_count"], 5)
        self.assertEqual(summary["examples"], [[1, 2, x] for x in range(91, 96)])
        self.assertEqual(summary["histogram"][0], math.comb(101 - 8, 3))
        expectation = sum(k * total for k, total in summary["histogram"].items()) / summary["total"]
        random = self.report["common"]["strategies"]["pre_window"]["random_expected_observed"]
        self.assertAlmostEqual(expectation, random, places=8)


if __name__ == "__main__":
    unittest.main()
