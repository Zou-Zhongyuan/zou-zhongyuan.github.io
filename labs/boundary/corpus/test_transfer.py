"""Independent checks of grouping, optimization, budgets and tie aggregation."""
from collections import Counter
from dataclasses import replace
from fractions import Fraction
from itertools import combinations
import json
import unittest

import transfer


class TransferTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.cases = transfer.load()
        cls.report = transfer.study()
        cls.folds = {row["project"]: row for row in cls.report["folds"]}
        cls.field = json.loads((transfer.FIELD / "results.json").read_bytes())
        cls.common = [c for c in cls.field["cases"] if c["domain"] == [0, 100]]

    def test_grouping_and_tracked_results(self):
        self.assertEqual(self.report, json.loads((transfer.HERE / "transfer.json").read_bytes()))
        self.assertEqual((self.report["projects"], self.report["pairs"]), (8, 9))
        self.assertEqual(self.report["candidates_per_fold"], 166650)
        self.assertEqual(self.report["paired_probes_per_policy"], 27)
        self.assertEqual(set(self.folds), {c["project"] for c in self.common})
        for project, row in self.folds.items():
            held = [c["record"] for c in self.common if c["project"] == project]
            self.assertCountEqual(row["test_records"], held)
            self.assertEqual(row["train_pairs"], 9 - len(held))
        self.assertCountEqual(self.folds["evhub/coconut"]["test_records"], [9652, 41949])

    def test_all_optima_against_direct_sets(self):
        # One pass over all triples, subtract each project's hits from the overall total.
        # This oracle uses the existing field analysis and no production bit masks.
        data = [(c["project"], set(c["differences"]["observed"])) for c in self.common]
        best = {p: -1 for p in self.folds}
        hist = {p: Counter() for p in self.folds}
        first = {}
        for triple in combinations(range(101), 3):
            hits = Counter(p for p, targets in data if not targets.isdisjoint(triple))
            total = sum(hits.values())
            for p in self.folds:
                train = total - hits[p]
                if train > best[p]:
                    best[p] = train
                    hist[p].clear()
                    first[p] = (list(triple), hits[p])
                if train == best[p]:
                    hist[p][str(hits[p])] += 1
        for p, row in self.folds.items():
            self.assertEqual(row["train_best_hits"], best[p])
            self.assertEqual(row["train_optima"], sum(hist[p].values()))
            self.assertEqual(row["optima_test_histogram"], dict(hist[p]))
            self.assertEqual((row["lex_first"], row["test_hits"]["lex_first"]), first[p])

    def test_held_out_data_cannot_choose_the_triple(self):
        project = "evhub/coconut"
        altered = [replace(c, differences=frozenset({100}), parent=100)
                   if c.project == project else c for c in self.cases]
        new = transfer.fold(altered, project)
        original = self.folds[project]
        for key in ("train_best_hits", "train_optima", "lex_first"):
            self.assertEqual(new[key], original[key])
        self.assertEqual(original["test_hits"]["lex_first"], 2)
        self.assertEqual(new["test_hits"]["lex_first"], 0)

    def test_controls_and_equal_cost(self):
        for t in range(101):
            window = transfer.parent_window(t)
            self.assertEqual(len(set(window)), 3)
            self.assertTrue(set(window) <= set(range(101)))
            self.assertIn(t, window)
        for case in self.common:
            window = case["strategies"]["pre_window"]["inputs"]
            self.assertEqual(list(transfer.parent_window(case["thresholds"][0])), window)
        for triple in list(transfer.FIXED.values()) + [r["lex_first"] for r in self.folds.values()]:
            self.assertEqual(len(set(triple)), 3)
            self.assertTrue(set(triple) <= set(range(101)))
        for name, field in (("export_upper", "upper"), ("export_best", "best"),
                            ("parent_window", "pre_window")):
            expected = self.field["common"]["strategies"][field]
            self.assertEqual(self.report["summary"][name]["hits"], expected["hits"]["observed"])

    def test_fold_weighting_and_ties(self):
        summary = self.report["summary"]
        for name, hits in (("export_upper", 0), ("export_best", 6), ("low", 7),
                           ("parent_window", 8), ("lex_first", 6), ("ties_min", 6),
                           ("ties_mean", 6 + Fraction(5, 485) + Fraction(5, 99)), ("ties_max", 8)):
            # Each non-upper policy hits both Coconut pairs, worth one project together.
            self.assertAlmostEqual(summary[name]["hits"], hits)
            self.assertAlmostEqual(summary[name]["pair_rate"], hits / 9)
            self.assertAlmostEqual(summary[name]["project_rate"], (hits - bool(hits)) / 8)
        self.assertEqual(self.folds["python/mypy"]["optima_test_histogram"], {"0": 480, "1": 5})
        self.assertEqual(self.folds["sphinx-doc/sphinx"]["optima_test_histogram"], {"0": 94, "1": 5})


if __name__ == "__main__":
    unittest.main()
