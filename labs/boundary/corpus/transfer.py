"""Leave one repository out when choosing a shared triple of input lengths."""
import argparse
from collections import Counter
from dataclasses import dataclass
from fractions import Fraction
from itertools import combinations
import json
from math import comb
from pathlib import Path

HERE = Path(__file__).resolve().parent
FIELD = HERE.parent / "field"
DOMAIN = range(101)
FIXED = {"export_upper": (49, 50, 51), "export_best": (1, 50, 51), "low": (0, 1, 2)}


@dataclass(frozen=True)
class Case:
    record: int
    project: str
    differences: frozenset[int]
    parent: int


def load():
    sources = json.loads((FIELD / "sources.json").read_bytes())
    observations = json.loads((FIELD / "observations.json").read_bytes())
    rows = {r["record"]: r for r in observations}
    ids = {s["record"] for s in sources}
    if len(ids) != len(sources) or len(rows) != len(observations) or ids != rows.keys():
        raise ValueError("Source and observation records must match one to one")
    cases = []
    for source in sources:
        if source["domain"] != [0, 100]:
            continue
        row = rows[source["record"]]
        changes = frozenset(d["n"] for d in row["differences"])
        if len(changes) != len(row["differences"]) or any(n not in DOMAIN for n in changes):
            raise ValueError(f"Invalid difference set at {row['record']}")
        cases.append(Case(row["record"], source["project"], changes, row["thresholds"][0]))
    return cases


def train_optima(train):
    """Each input covers a bit per training pair. Keep all maximizing triples in order."""
    masks = [sum(1 << i for i, case in enumerate(train) if n in case.differences)
             for n in DOMAIN]
    best = -1
    ties = []
    for a, b, c in combinations(DOMAIN, 3):
        hits = (masks[a] | masks[b] | masks[c]).bit_count()
        if hits > best:
            best = hits
            ties.clear()
        if hits == best:
            ties.append((a, b, c))
    return best, ties


def parent_window(t):
    left = min(max(t - 1, 0), 98)
    return (left, left + 1, left + 2)


def score(cases, triple):
    return sum(not case.differences.isdisjoint(triple) for case in cases)


def fold(cases, project):
    train = [c for c in cases if c.project != project]
    test = [c for c in cases if c.project == project]
    best, ties = train_optima(train)
    chosen = ties[0]
    distribution = Counter(score(test, triple) for triple in ties)
    hits = {name: score(test, triple) for name, triple in FIXED.items()}
    hits["parent_window"] = sum(score([c], parent_window(c.parent)) for c in test)
    hits["lex_first"] = score(test, chosen)
    return {
        "project": project,
        "test_records": [c.record for c in test],
        "train_pairs": len(train),
        "train_best_hits": best,
        "train_optima": len(ties),
        "lex_first": list(chosen),
        "test_hits": hits,
        "optima_test_histogram": {str(k): v for k, v in sorted(distribution.items())},
    }


def tied_hits(row):
    hist = {int(k): v for k, v in row["optima_test_histogram"].items()}
    return {
        "ties_min": min(hist),
        "ties_mean": Fraction(sum(k * v for k, v in hist.items()), sum(hist.values())),
        "ties_max": max(hist),
    }


def rounded(n):
    return round(float(n), 8) if isinstance(n, Fraction) else n


def study():
    cases = load()
    folds = [fold(cases, project) for project in sorted({c.project for c in cases})]
    totals = Counter()
    rates = Counter()
    for row in folds:
        tied = tied_hits(row)
        row["optima_test_hits"] = {name: rounded(h) for name, h in tied.items()}
        for name, h in (row["test_hits"] | tied).items():
            totals[name] += h
            rates[name] += Fraction(h, len(row["test_records"]))
    summary = {
        name: {"hits": rounded(n), "pair_rate": rounded(Fraction(n, len(cases))),
               "project_rate": rounded(rates[name] / len(folds))}
        for name, n in totals.items()
    }
    return {
        "pairs": len(cases), "projects": len(folds), "paired_probes_per_policy": 3 * len(cases),
        "candidates_per_fold": comb(len(DOMAIN), 3),
        "fixed": {name: list(triple) for name, triple in FIXED.items()},
        "summary": summary, "folds": folds,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="compare with the tracked transfer.json")
    report = study()
    content = (json.dumps(report, indent=2, sort_keys=True) + "\n").encode()
    path = HERE / "transfer.json"
    if parser.parse_args().check:
        if not path.is_file() or path.read_bytes() != content:
            raise SystemExit("Missing or stale transfer.json")
    else:
        path.write_bytes(content)
    for name, result in report["summary"].items():
        print(f"{name:15} {result['hits']}/{report['pairs']} pairs, "
              f"{result['project_rate']:.2%} project average")


if __name__ == "__main__":
    main()
