"""Offline analysis of function-version differences and boundary probe budgets."""
import argparse
from collections import Counter, defaultdict
from itertools import combinations
from fractions import Fraction
import json
import math
import operator
from pathlib import Path
from statistics import mean

BASE = Path(__file__).resolve().parent
FIXED = {"upper": [49, 50, 51], "best": [1, 50, 51],
         "four": [0, 1, 50, 51], "both": [0, 1, 2, 49, 50, 51]}
OPS = {"<": operator.lt, ">": operator.gt, "<=": operator.le, "==": operator.eq}
OBSERVABLES = ("observed", "exception_bit", "guard_alone")


def read(name):
    return json.loads((BASE / name).read_bytes())


def random_probability(N, hits, k):
    """Uniform, distinct inputs without replacement, matching this case's cost."""
    return 1 - Fraction(math.comb(N - hits, k), math.comb(N, k))


def strategies(lo, hi, old, new):
    def clamp(n):
        return max(lo, min(hi, n))

    plans = {key: [x for x in suite if lo <= x <= hi] for key, suite in FIXED.items()}
    for label, t in (("pre", old), ("post", new)):
        plans[label] = [clamp(t)]
        plans[label + "_neighbors"] = sorted({clamp(t + delta) for delta in (-1, 0, 1)})
        # A distinct-input matched-cost alternative to clamping each point.
        k = min(hi - lo + 1, 3)
        left = min(max(lo, t - 1), hi - k + 1)
        plans[label + "_window"] = list(range(left, left + k))
    return plans


def case_data(source, row):
    lo, hi = source["domain"]
    n_inputs = hi - lo + 1
    observations = row["differences"]
    old, new = row["thresholds"]
    compare = OPS[row["comparison"]]
    targets = {
        "observed": [r["n"] for r in observations],
        "exception_bit": [r["n"] for r in observations if
                          ("exception" in r["before"]) != ("exception" in r["after"])],
        "guard_alone": [n for n in range(lo, hi + 1) if compare(n, old) != compare(n, new)],
    }
    runs = {}
    for name, points in strategies(lo, hi, old, new).items():
        k = len(points)
        hits = {key: bool(set(points).intersection(xs)) for key, xs in targets.items()}
        runs[name] = dict(inputs=points, budget=k, hits=hits,
                          random_observed=float(random_probability(n_inputs, len(targets["observed"]), k)))
    return dict(record=row["record"], project=source["project"], function=source["function"],
                commit_url=f"https://github.com/{source['project']}/commit/{source['after']['commit']}",
                domain=[lo, hi], thresholds=[old, new], differences=targets,
                visits=[len(row[s]["guard_visits"]) for s in ("before", "after")], strategies=runs)


def aggregate(cases):
    strategies = {}
    for name in cases[0]["strategies"]:
        rows = [c["strategies"][name] for c in cases]
        by_project = defaultdict(list)
        for c, row in zip(cases, rows):
            by_project[c["project"]].append(int(row["hits"]["observed"]))
        macro = mean(mean(v) for v in by_project.values())
        omissions = [mean(rates) for omitted in by_project
                     if (rates := [mean(v) for p, v in by_project.items() if p != omitted])]
        strategies[name] = {
            "budget": sum(r["budget"] for r in rows),
            "hits": {key: sum(r["hits"][key] for r in rows) for key in OBSERVABLES},
            "projects_with_hit": sum(any(v) for v in by_project.values()),
            "macro_observed_rate": round(macro, 8),
            "leave_one_project_out_range": [round(min(omissions), 8), round(max(omissions), 8)],
            "random_expected_observed": round(math.fsum(r["random_observed"] for r in rows), 8),
        }
    return {
        "pairs": len(cases), "projects": len(set(c["project"] for c in cases)),
        "paired_inputs": sum(c["domain"][1] - c["domain"][0] + 1 for c in cases),
        "distinguishable": {key: sum(bool(c["differences"][key]) for c in cases)
                            for key in OBSERVABLES},
        "strategies": strategies,
    }


def shared_triples(cases):
    """Exact retrospective benchmark. The same three inputs run on each pair."""
    masks = [sum(1 << i for i, c in enumerate(cases) if n in c["differences"]["observed"])
             for n in range(101)]
    histogram = Counter()
    examples = []
    best = -1
    for a, b, c in combinations(range(101), 3):
        score = (masks[a] | masks[b] | masks[c]).bit_count()
        histogram[score] += 1
        if score > best:
            best = score
            examples = []
        if score == best and len(examples) < 10:
            examples.append([a, b, c])
    return dict(total=sum(histogram.values()), histogram=dict(histogram), best=best,
                best_count=histogram[best], examples=examples)


def analyze():
    sources = read("sources.json")
    records = {r["record"]: r for r in read("observations.json")}
    if set(records) != {s["record"] for s in sources}:
        raise ValueError("Unpaired source or observation")
    cases = [case_data(c, records[c["record"]]) for c in sources]
    common = [c for c in cases if c["domain"] == [0, 100]]
    return {
        "schema": 1,
        "common": aggregate(common),
        "shared_triples": shared_triples(common),
        "all": aggregate(cases),
        "cases": cases,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="require the tracked artifact to match")
    args = parser.parse_args()
    data = analyze()
    path = BASE / "results.json"
    content = (json.dumps(data, sort_keys=True, indent=2) + "\n").encode()
    if args.check:
        if path.read_bytes() != content:
            raise SystemExit("Stale historical analysis. Inspect before regenerating.")
    else:
        path.write_bytes(content)
    for scope in ("common", "all"):
        group = data[scope]
        print(scope, group["projects"], "projects", group["pairs"], "pairs",
              group["paired_inputs"], "paired inputs")
        for name, summary in group["strategies"].items():
            print(f"{name:17} {summary['budget']:3} probes", summary["hits"],
                  "random mean", summary["random_expected_observed"])


if __name__ == "__main__":
    main()
