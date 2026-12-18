"""ManySStuBs4J: project-disjoint analysis of ordered comparison edits only."""
import argparse
from collections import Counter, defaultdict
from hashlib import sha256
import json
from operator import lt, le, eq, ne, ge, gt
from pathlib import Path
from random import Random
import re

HERE = Path(__file__).resolve().parent
FILES = {"sstubs":"b6477275296d35ae10274fefd2a0b68295817991b335832eabc8695853dc15e6",
         "sstubsLarge":"5da7d44c3238ee9f69b897b1fc69e8d0e251cff584b57098aae022d962148bc2"}
OPS = {"<":lt, "<=":le, "==":eq, "!=":ne, ">=":ge, ">":gt}
COMPARISON = re.compile(r'([^<>=!&|?"\'\n]+?) (<=|>=|==|!=|<|>) ([^<>=!&|?"\'\n]+)')
PROBES = {"left":[-1], "equal":[0], "right":[1], "flanks":[-1,1],
          "left_center":[-1,0], "right_center":[0,1], "all":[-1,0,1]}


def changed(a, b):
    """Read one unambiguous infix comparison with unchanged operands."""
    u, v = COMPARISON.fullmatch(a), COMPARISON.fullmatch(b)
    if not (u and v and u[2] != v[2] and (u[1],u[3]) == (v[1],v[3])):
        return None
    if {u[2],v[2]} == {"==","!="}:
        return None  # may be object identity or boolean equality
    return u[2],v[2]


def collect(path):
    base_projects, base_commits, seen = set(), set(), set()
    samples = {}
    for name, digest in FILES.items():
        blob = (path / name).read_bytes()
        if sha256(blob).hexdigest() != digest:
            raise ValueError("Snapshot checksum mismatch for " + name)
        rows = json.loads(blob)
        stats = Counter()
        included = []
        for i,r in enumerate(rows):
            p, sha = r["projectName"].casefold(),r["fixCommitSHA1"]
            if name == "sstubs":
                base_projects.add(p)
                base_commits.add(sha)
            if r["bugType"] != "CHANGE_OPERATOR":
                stats["different_pattern"] += 1
                continue
            if name != "sstubs" and (p in base_projects or sha in base_commits):
                stats["development_overlap"] += 1
                continue
            if re.search(r'(^|/)(test|tests|testsrc|androidtest)/|tests?\.java$',r["bugFilePath"], re.I):
                stats["test_path"] += 1
                continue
            pair = changed(r["sourceBeforeFix"], r["sourceAfterFix"])
            if not pair:
                stats["outside_grammar"] += 1
                continue
            key=(p, sha, r["bugFilePath"], r["bugNodeStartChar"])
            if key in seen:
                stats["repeated_site"] += 1
                continue
            seen.add(key)
            stats["included"] += 1
            included.append([i,p,sha,*pair])
        samples[name] = dict(rows=len(rows), projects=len({r["projectName"].casefold() for r in rows}),
                             flow=dict(stats), records=included)
    return samples


def distinguishes(row, probes):
    old, new = OPS[row[3]],OPS[row[4]]
    return any(old(x,0) != new(x,0) for x in probes)


def score(rows, probes):
    counts = defaultdict(list)
    for row in rows:
        counts[row[1]].append(distinguishes(row, probes))
    means = {key:sum(values)/len(values) for key,values in sorted(counts.items())}
    return sum(map(sum,counts.values())),means


def compare(rows, chosen, comparator):
    """Paired project means and a descriptive project bootstrap, no row independence."""
    _,a = score(rows,chosen)
    _,b = score(rows,comparator)
    deltas = [a[p]-b[p] for p in a]
    n = len(deltas)
    rng = Random(493051)
    draws = sorted(sum(rng.choices(deltas,k=n))/n for _ in range(10000))
    return {"difference":round(sum(deltas)/n,6),
            "bootstrap95":[round(draws[i],6) for i in (249,9749)],
            "projects_win_tie_loss":[sum(x>0 for x in deltas),
                                     sum(x==0 for x in deltas),sum(x<0 for x in deltas)]}


def summarize(rows):
    results = {}
    for name,values in PROBES.items():
        n, fractions = score(rows,values)
        results[name] = {"detected":n, "macro":round(sum(fractions.values())/len(fractions),6)}
    patterns = Counter((r[3],r[4]) for r in rows)
    return {"n":len(rows),"projects":len({r[1] for r in rows}),"fixes":len({r[2] for r in rows}),
            "edits":[[a,b,v] for (a,b),v in sorted(patterns.items())],
            "probes":results,
            "miscentered":[[shift,score(rows,range(shift-1,shift+2))[0]] for shift in range(-2,3)]}


def cut_baseline(rows, index):
    """Test both sides of the local cut, only where that side has one ordered cut."""
    chosen = [r for r in rows if r[index] in ("<",">","<=",">=")]
    cut = {">=":[-1,0], "<":[-1,0], "<=":[0,1], ">":[0,1]}
    return {"eligible":len(chosen), "at_cut":sum(distinguishes(r,cut[r[index]]) for r in chosen),
            "equal_right":score(chosen,[0,1])[0], "flanks":score(chosen,[-1,1])[0]}


def study(samples):
    dev, test = (samples[k]["records"] for k in FILES)
    if ({r[1] for r in dev} & {r[1] for r in test}) or ({r[2] for r in dev} & {r[2] for r in test}):
        raise ValueError("Development and transfer overlap")
    info = summarize(dev)
    # Use project-macro scores, with a fixed left-first order for exact ties.
    preferred = max(("left_center","right_center"),key=lambda k:info["probes"][k]["macro"])
    unique = list({(r[1],r[2],r[3],r[4]):r for r in test}.values())
    return {"development":info, "transfer":summarize(test), "deduplicate_commit_operator":summarize(unique),
            "preferred":preferred, "paired_transfer":compare(test,PROBES[preferred],PROBES["flanks"]),
            "before_cut":cut_baseline(test,3), "after_cut":cut_baseline(test,4),
            "preferred_vs_alternative":compare(test, PROBES[preferred],
                PROBES["left_center" if preferred == "right_center" else "right_center"]),
            "seed":493051, "resamples":10000}


def persist(file, data, check):
    text = (json.dumps(data, sort_keys=True, indent=2)+"\n").encode()
    if check:
        if text != (HERE/file).read_bytes():
            raise SystemExit(file+" mismatch")
    else:
        (HERE/file).write_bytes(text)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data", type=Path, help="directory with sstubs and sstubsLarge")
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    if args.data:
        samples = collect(args.data)
        persist("edits.json", samples, args.check)
    else:
        samples = json.loads((HERE / "edits.json").read_bytes())
    out = study(samples)
    persist("java.json", out, args.check)
    for label,d in samples.items():
        print(label,d["rows"],d["projects"],d["flow"])
    for key in ("development","transfer","deduplicate_commit_operator"):
        print(key,{k:v for k,v in out[key].items() if k!="edits"})
    print(out["preferred"],out["paired_transfer"])
