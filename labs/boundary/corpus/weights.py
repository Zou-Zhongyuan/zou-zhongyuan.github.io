"""Compare edit, output, kill-set and minimal-set weighting, including all triples."""
from collections import Counter
from itertools import combinations
import json
from pathlib import Path
import argparse

HERE = Path(__file__).resolve().parent


def study():
    data = json.loads((HERE.parent / "results.json").read_bytes())
    mutants = data["mutants"]
    vectors = [frozenset(map(int, m["diffs"])) for m in mutants]
    edits = [v for v, m in zip(vectors, mutants) for _ in range(1 + len(m["aliases"]))]
    unique = set(vectors)
    minimal = [s for s in unique if not any(t < s for t in unique)]
    results = {}
    for label, targets in [("edits", edits), ("behaviors", vectors),
                           ("detection_sets", unique), ("minimal_sets", minimal)]:
        def score(s):
            return sum(not target.isdisjoint(s) for target in targets)
        hist = Counter(score(s) for s in combinations(data["domain"], 3))
        results[label] = {"targets":len(targets), "upper":score([49,50,51]),
                          "replacement":score([1,50,51]), "best":max(hist),
                          "optima":hist[max(hist)], "minimum":score([0,1,50,51])}
    return results


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true")
    file = HERE / "weights.json"
    text = json.dumps(study(), indent=2, sort_keys=True) + "\n"
    if parser.parse_args().check:
        if file.read_bytes() != text.encode():
            raise SystemExit("Weights changed")
    else:
        file.write_bytes(text.encode())
    print(text)
