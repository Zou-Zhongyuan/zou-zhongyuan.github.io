import itertools
import json
from pathlib import Path
import unittest
import java

HERE = Path(__file__).resolve().parent


class ComparisonStudy(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.collections = json.loads((HERE / 'edits.json').read_bytes())
        cls.summary = json.loads((HERE / 'java.json').read_bytes())

    def test_filters(self):
        self.assertEqual(java.changed("p < q", "p == q"), ("<", "=="))
        for old, new in [("p == q", "p != q"), ("p < q", "r > q"),
                         ("p < q", "p < q"), ("x < y && z", "x > y && z"),
                         ("1 > y", "1 <= x"), ("x", "x > y")]:
            self.assertIsNone(java.changed(old, new))

    def test_split_and_flow(self):
        dev, holdout = [self.collections[k] for k in ('sstubs', 'sstubsLarge')]
        for key in (1, 2):
            self.assertFalse(set(r[key] for r in dev['records']) &
                             set(r[key] for r in holdout['records']))
        for group in (dev, holdout):
            self.assertEqual(group['flow']['included'], len(group['records']))
            self.assertEqual(sum(group['flow'].values()), group['rows'])
            self.assertEqual(len(set(r[0] for r in group['records'])), len(group['records']))

    def test_independent_sign_table(self):
        truth = {'<': {0}, '<=': {0, 1}, '==': {1}, '!=': {0, 2}, '>': {2}, '>=': {1, 2}}
        for a, b in itertools.permutations(truth, 2):
            for s in java.PROBES.values():
                self.assertEqual(java.distinguishes([None]*3+[a,b], s),
                                 bool((truth[a] ^ truth[b]) & {x+1 for x in s}))
        for group, key in [('sstubs','development'), ('sstubsLarge','transfer')]:
            rows = self.collections[group]['records']
            for name, s in java.PROBES.items():
                count = sum(bool((truth[a] ^ truth[b]) & {x+1 for x in s})
                            for _, _, _, a, b in rows)
                self.assertEqual(count, self.summary[key]['probes'][name]['detected'])

    def test_two_point_ranking_reverses(self):
        for key, sign in [('development', 1), ('transfer', -1)]:
            p = self.summary[key]['probes']
            self.assertGreater(sign*(p['right_center']['macro'] - p['left_center']['macro']), 0)
        self.assertEqual(self.summary['preferred'], 'right_center')
