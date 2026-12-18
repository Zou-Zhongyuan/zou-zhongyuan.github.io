"""Independent checks for the policy, mutation matrix and exact subset counts."""

import itertools
import math
import unittest
from collections import Counter

import experiment as study
from boundary_check import export_status


class TestContract(unittest.TestCase):
    def test_partition_endpoints_and_an_interior_value(self):
        for x, expected in (
            (0, (False, 0, False)), (1, (True, 49, False)), (25, (True, 25, False)),
            (49, (True, 1, False)), (50, (True, 0, True)), (51, (False, 0, False)),
            (10**100, (False, 0, False)),
        ):
            result = export_status(x)
            self.assertEqual(result, expected)
            self.assertEqual(tuple(map(type, result)), (bool, int, bool))

    def test_invalid_inputs_are_outside_scoring_domain(self):
        class Subclass(int):
            pass

        for x in (-1, True, False, Subclass(3), 50.0, "50", None):
            with self.subTest(x=x), self.assertRaises(ValueError):
                export_status(x)


class TestExperiment(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        result = cls.result = study.experiment()
        cls.policies = {edit.id: edit.compile() for edit in study.mutations()}
        cls.domain = result["domain"]
        cls.mutants = result["mutants"]

    def masks(self, mode):
        return study.detection_masks(self.domain, self.result["reference"], self.mutants, mode)

    def test_controls_aliases_and_full_vectors(self):
        self.assertEqual(len(self.policies), 31)
        self.assertEqual(len(self.mutants), 29)
        self.assertEqual(self.result["equivalent"], [])
        self.assertEqual({m["id"]: m["aliases"] for m in self.mutants if m["aliases"]},
                         {"L5": ["count >= 2"], "U1": ["count <= limit - 1"]})
        reference = tuple(export_status(x) for x in self.domain)
        vectors = {tuple(policy(x, 50) for x in self.domain) for policy in self.policies.values()}
        self.assertNotIn(reference, vectors)
        for edit in study.CONTROLS:
            policy = edit.compile()
            self.assertEqual(tuple(policy(x, 50) for x in self.domain), reference)
        restored = {tuple(m["diffs"].get(str(x), reference[x]) for x in self.domain)
                    for m in self.mutants}
        self.assertEqual(restored, vectors)

    def test_modes_and_upper_suite(self):
        self.assertEqual(self.result["suites"]["upper"], [49, 50, 51])
        for mode, hit, detectable, signatures in (("full", 26, 29, 21), ("allowed", 9, 12, 12)):
            masks = self.masks(mode)
            upper = study.union(masks, [49, 50, 51])
            all_points = study.union(masks, self.domain)
            self.assertEqual(upper.bit_count(), hit)
            self.assertEqual(all_points.bit_count(), detectable)
            self.assertEqual(self.result["modes"][mode]["signatures"], signatures)
            self.assertEqual(study.union(masks, [0, 1, 2, 49, 50, 51]), all_points)
            self.assertEqual({m["id"] for j, m in enumerate(self.mutants)
                              if (all_points ^ upper) & (1 << j)}, {"L4", "L5", "L6"})

    def test_every_three_point_subset_against_histogram(self):
        for mode in ("full", "allowed"):
            masks = self.masks(mode)
            row = self.result["modes"][mode]["random"][3]
            counts = Counter((a | b | c).bit_count() for a, b, c in itertools.combinations(masks, 3))
            self.assertEqual(row["histogram"], {str(k): str(n) for k, n in counts.items()})
            self.assertEqual((row["best"], int(row["best_count"])), (max(counts), counts[max(counts)]))
        self.assertEqual(self.result["modes"]["full"]["random"][3]["best_count"], "1")
        self.assertEqual(study.union(self.masks("full"), [1, 50, 51]).bit_count(), 28)

    def test_all_budgets_against_closed_forms(self):
        n = len(self.domain)
        for mode, metrics in self.result["modes"].items():
            masks = self.masks(mode)
            sizes = [sum(bool(mask & (1 << j)) for mask in masks) for j in range(len(self.mutants))]
            self.assertEqual(len(metrics["random"]), n + 1)
            for k, row in enumerate(metrics["random"]):
                total = math.comb(n, k)
                expected = sum(total - math.comb(n - size, k) for size in sizes) / total
                full_count = math.comb(n - 4, k - 4) if k >= 4 else 0
                self.assertEqual(row["expected"], expected)
                self.assertEqual(row["p_full"], full_count / total)
                self.assertEqual(int(row["all"]), full_count)
                self.assertEqual(sum(map(int, row["histogram"].values())), total)
                self.assertEqual(int(row["total"]), total)
            self.assertEqual(metrics["minimum"], {"size": 4, "count": 1, "example": [0, 1, 50, 51]})

    def test_general_witnesses_including_smallest_admissible_domain(self):
        settings = [(2, 3), *((r["limit"], r["domain_max"]) for r in self.result["sensitivity"])]
        for limit, maximum in settings:
            with self.subTest(limit=limit, maximum=maximum):
                required = {"L6": 0, "L5": 1, "U1": limit, "U7": limit + 1}
                vectors = {}
                for name, policy in self.policies.items():
                    vector = tuple(policy(x, limit) for x in range(maximum + 1))
                    witnesses = {x for x, value in enumerate(vector)
                                 if value != study.specification(x, limit)}
                    self.assertFalse(witnesses.isdisjoint(required.values()), name)
                    if name in required:
                        self.assertEqual(witnesses, {required[name]})
                    vectors[vector] = witnesses
                for triple in itertools.combinations(required.values(), 3):
                    missed = sum(xs.isdisjoint(triple) for xs in vectors.values())
                    if 0 in triple:
                        self.assertGreaterEqual(missed, 2)
                    else:
                        self.assertEqual(missed, 1)

    def test_an_extra_fault_can_make_49_essential(self):
        # A two-slot display threshold hides the last remaining slot. This
        # deliberately constructed counterexample is excluded from the study.
        mutant = study.Edit("extra", "remaining", "", "limit - count if allowed else 0",
                            "limit - count if allowed and limit - count >= 2 else 0").compile()
        self.assertEqual([x for x in self.domain if mutant(x, 50) != export_status(x)], [49])

    def test_subset_counts_when_no_output_is_observable(self):
        metrics = study.analyse([0, 0, 0], 4)
        self.assertEqual(metrics["minimum"], {"size": 0, "count": 1, "example": []})
        self.assertEqual([r["p_full"] for r in metrics["random"]], [1.0] * 4)


if __name__ == "__main__":
    unittest.main()
