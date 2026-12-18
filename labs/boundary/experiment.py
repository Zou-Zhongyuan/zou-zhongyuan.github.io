"""First-order mutation experiment for the export policy. No third-party packages."""

from __future__ import annotations

import argparse
import inspect
import json
import math
from collections import defaultdict
from dataclasses import dataclass
from pathlib import Path
from typing import Callable

from boundary_check import LIMIT, _status, export_status

Status = tuple[bool, int, bool]
Policy = Callable[[int, int], Status]
RESULTS = Path(__file__).with_name("results.json")


@dataclass(frozen=True)
class Edit:
    id: str
    group: str
    label: str
    original: str
    expression: str

    def compile(self) -> Policy:
        """Apply one hard-coded edit to local source. No user-provided code."""
        source = inspect.getsource(_status)
        if source.count(self.original) != 1:
            raise RuntimeError(f"{self.id} requires exactly one site: {self.original}")
        namespace = {}
        modified = source.replace(self.original, self.expression)
        exec(compile(modified, f"<mutant {self.id}>", "exec"), namespace)
        return namespace["_status"]


def mutations():
    sites = (
        ("L", "lower", "下界", ">=", "1", "0", "2"),
        ("U", "upper", "上界", "<=", "limit", "limit - 1", "limit + 1"),
        ("F", "at_limit", "满额", "==", "limit", "limit - 1", "limit + 1"),
    )
    for prefix, group, label, op, rhs, below, above in sites:
        original = f"count {op} {rhs}"
        alternatives = [o for o in ("<", "<=", "==", "!=", ">=", ">") if o != op]
        for i, other in enumerate(alternatives, 1):
            yield Edit(f"{prefix}{i}", group, f"{label}判断改为 {other}",
                       original, f"count {other} {rhs}")
        yield Edit(f"{prefix}6", group, f"{label}阈值减一", original, f"count {op} {below}")
        yield Edit(f"{prefix}7", group, f"{label}阈值加一", original, f"count {op} {above}")

    for i, (label, expr) in enumerate((
        ("余量改为相加", "limit + count"),
        ("余量改为相乘", "limit * count"),
        ("余量固定为上限", "limit"),
        ("余量返回已选数", "count"),
        ("余量少算一条", "limit - 1 - count"),
        ("余量多算一条", "limit + 1 - count"),
    ), 1):
        yield Edit(f"R{i}", "remaining", label, "limit - count", expr)
    original = "limit - count if allowed else 0"
    yield Edit("R7", "remaining", "余量条件取反", original, "limit - count if not allowed else 0")
    yield Edit("R8", "remaining", "拒绝时仍算余量", original, "limit - count")
    yield Edit("R9", "remaining", "余量恒为零", original, "0")
    yield Edit("R10", "remaining", "拒绝时余量为一", original, "limit - count if allowed else 1")


# Identity controls are verified but never included in the mutation score.
CONTROLS = (
    Edit("C1", "lower", "下界等价改写", "count >= 1", "count > 0"),
    Edit("C2", "upper", "上界等价改写", "count <= limit", "count < limit + 1"),
    Edit("C3", "at_limit", "满额等价改写", "count == limit", "allowed and remaining == 0"),
)


def specification(count: int, limit: int) -> Status:
    """Independent partition oracle on the non-negative integer study domain."""
    if count == 0 or count > limit:
        return False, 0, False
    if count == limit:
        return True, 0, True
    return True, limit - count, False


def classify(limit, domain, policies):
    reference = tuple(specification(x, limit) for x in domain)
    controls = [_status, *(edit.compile() for edit in CONTROLS)]
    if limit == LIMIT:
        controls.append(lambda x, _: export_status(x))
    for control in controls:
        if tuple(control(x, limit) for x in domain) != reference:
            raise RuntimeError("Control differs from specification")

    classes, equivalent = {}, []
    for edit, policy in policies:
        vector = tuple(policy(x, limit) for x in domain)
        if vector == reference:
            equivalent.append(edit.id)
        elif vector in classes:
            classes[vector]["aliases"].append(edit.expression)
        else:
            classes[vector] = {
                "id": edit.id, "group": edit.group, "label": edit.label,
                "original": edit.original, "expression": edit.expression, "aliases": [],
                "diffs": {str(x): y for x, y in zip(domain, vector) if y != reference[x]},
            }
    return reference, list(classes.values()), equivalent


def detection_masks(domain, reference, mutants, mode):
    """Bit j in masks[x] means that input x detects full-output class j."""
    masks = [0] * len(domain)
    for j, mutant in enumerate(mutants):
        for key, result in mutant["diffs"].items():
            x = int(key)
            if mode == "full" or result[0] != reference[x][0]:
                masks[x] |= 1 << j
    return masks


def union(masks, suite):
    observed = 0
    for x in suite:
        observed |= masks[x]
    return observed


def minimum_example(masks, target):
    """Keep the shortest, then lexicographically first witness for each union."""
    best = {0: ()}
    for x, mask in enumerate(masks):
        for seen, prefix in list(best.items()):
            key = seen | mask
            candidate = prefix + (x,)
            if key not in best or (len(candidate), candidate) < (len(best[key]), best[key]):
                best[key] = candidate
    return list(best[target])


def subset_counts(masks, budget):
    """Count unordered subsets by cardinality and union, without replacement."""
    counts = [defaultdict(int) for _ in range(budget + 1)]
    counts[0][0] = 1
    for i, mask in enumerate(masks, 1):
        # Reverse order ensures that the current input can only be included once.
        for k in range(min(i, budget), 0, -1):
            for previous, n in counts[k - 1].items():
                counts[k][previous | mask] += n
    return counts


def analyse(masks, n_classes, budget=None):
    domain = range(len(masks))
    target = union(masks, domain)
    example = minimum_example(masks, target)
    size = len(example)
    if budget is None:
        budget = len(domain)
    counts = subset_counts(masks, max(size, budget))
    random = []
    for k, row in enumerate(counts):
        total = math.comb(len(domain), k)
        if sum(row.values()) != total:
            raise RuntimeError("Subset count invariant failed")
        distribution = defaultdict(int)
        for seen, n in row.items():
            distribution[seen.bit_count()] += n
        hits = sum(score * n for score, n in distribution.items())
        best = max(distribution)
        all_detected = row.get(target, 0)
        random.append({"expected": hits / total, "p_full": all_detected / total,
                       "best": best, "best_count": str(distribution[best]),
                       "histogram": {str(s): str(distribution[s]) for s in sorted(distribution)},
                       "total": str(total), "all": str(all_detected)})
    minimum = next(k for k, row in enumerate(counts) if target in row)
    if minimum != size:
        raise RuntimeError("Minimum witness and counting algorithms disagree")
    signatures = {tuple(x for x in domain if masks[x] & (1 << j)) for j in range(n_classes)}
    return {"detectable": target.bit_count(), "signatures": len(signatures - {()}),
            "minimum": {"size": size, "count": counts[size][target], "example": example},
            "random": random}


def run(limit, domain_max, policies, *, summary=False):
    domain = list(range(domain_max + 1))
    reference, mutants, equivalent = classify(limit, domain, policies)
    masks = detection_masks(domain, reference, mutants, "full")
    full = analyse(masks, len(mutants), budget=3 if summary else None)
    upper = [limit - 1, limit, limit + 1]
    both = sorted({0, 1, 2, *upper})
    minimum = full["minimum"]["example"]
    if summary:
        return {"limit": limit, "domain_max": domain_max, "classes": len(mutants),
                "upper": union(masks, upper).bit_count(), "both": union(masks, both).bit_count(),
                "minimum": minimum, "random3": full["random"][3]["expected"]}
    allowed = detection_masks(domain, reference, mutants, "allowed")
    return {
        "schema": 1, "limit": limit, "domain": domain,
        "candidates": len(policies), "equivalent": equivalent, "controls": len(CONTROLS),
        "reference": reference, "mutants": mutants,
        "suites": {"upper": upper, "both": both, "minimum": minimum},
        "modes": {"full": full, "allowed": analyse(allowed, len(mutants))},
    }


def experiment():
    policies = [(edit, edit.compile()) for edit in mutations()]
    results = run(LIMIT, 2 * LIMIT, policies)
    settings = [(n, 2 * n) for n in (2, 3, 5, 10, 25, 50, 100, 250)]
    settings += [(LIMIT, n) for n in (51, 60, 75, 150, 250, 500)]
    results["sensitivity"] = [run(n, end, policies, summary=True) for n, end in settings]
    return results


def serialize(results):
    return json.dumps(results, ensure_ascii=False, separators=(",", ":")) + "\n"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="compare with the stored artifact")
    args = parser.parse_args()
    results = experiment()
    data = serialize(results).encode()
    if args.check:
        if RESULTS.read_bytes() != data:
            raise SystemExit("results.json is stale. Run experiment.py and inspect the changes.")
    else:
        RESULTS.write_bytes(data)
    for mode, metrics in results["modes"].items():
        masks = detection_masks(results["domain"], results["reference"], results["mutants"], mode)
        print(f"{mode}: {metrics['detectable']} of {len(results['mutants'])} classes detectable")
        for name, suite in results["suites"].items():
            score = union(masks, suite).bit_count()
            expected = metrics["random"][len(suite)]["expected"]
            print(f"  {name:<8} {suite} detects {score}, random expectation {expected:.4f}")


if __name__ == "__main__":
    main()
