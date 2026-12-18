"""Re-execute reviewed, hash-pinned function pairs from the public source cache."""
from __future__ import annotations

import argparse
import ast
import csv
import hashlib
import io
import json
from pathlib import Path
import re
import subprocess
import sys
import textwrap

from fixtures import ADAPTERS, EXPECTED_ERRORS

BASE = Path(__file__).resolve().parent
SOURCES = json.loads((BASE / "sources.json").read_text(encoding="utf-8"))
CSV_URL = "https://zenodo.org/api/records/4466930/files/pysstubs.csv/content"
CSV_SHA = "9fd2311fc6c52741a21f03b3e9cdf453e3f0fed1864bd6c28ae7514bfa1124f5"
GUARD = re.compile(r"if len\(([a-zA-Z_]\w*)\) (<=|>=|<|>|==|!=) ([0-9]+):")
EXCLUDED = {29502, 29503, 29504, 29505, 59576, 50236}


def cached(path, url, expected, download):
    if download and not path.exists():
        print("Fetching", url, flush=True)
        data = subprocess.check_output([
            "curl", "--disable", "--fail", "--silent", "--show-error", "--location",
            "--retry", "2", "--max-time", "300", "--proto", "=https", url,
        ])
        if hashlib.sha256(data).hexdigest() != expected:
            raise ValueError(f"Unexpected download content at {url}")
        path.parent.mkdir(exist_ok=True, parents=True)
        path.write_bytes(data)
    data = path.read_bytes()
    if hashlib.sha256(data).hexdigest() != expected:
        raise ValueError(f"Unexpected content for {path}")
    return data


def screen(data):
    candidates = {}
    for position, row in enumerate(csv.DictReader(io.StringIO(data.decode("utf-8"))), 1):
        a, b = [GUARD.fullmatch(row[key]) for key in ("line_before", "line_after")]
        if a and b and a[1] == b[1] and a[0] != b[0] and max(int(a[3]), int(b[3])) <= 100:
            candidates[position] = row
    if position != 73013 or set(candidates) != set(ADAPTERS) | EXCLUDED:
        raise ValueError("PySStuBs selection changed")
    return candidates


def source(case, side, row, cache, download):
    info = case[side]
    url = f"https://raw.githubusercontent.com/{case['project']}/{info['commit']}/{case['path']}"
    data = cached(cache / (info["sha256"] + ".src"), url, info["sha256"], download)
    blob = hashlib.sha1(f"blob {len(data)}\0".encode() + data).hexdigest()
    if blob != row[f"file_{side}_woc_sha"] or blob != info["git_blob"]:
        raise ValueError(f"Historical blob mismatch at {url}")
    lines = data.decode("utf-8").splitlines()
    if lines[case["guard"] - 1].strip() != row[f"line_{side}"]:
        raise ValueError(f"Guard mismatch at {url}")
    first, last = case["span"]
    body = textwrap.dedent("\n".join(lines[first - 1:last]))
    tree = ast.parse(body)
    fn, = tree.body
    if not isinstance(fn, ast.FunctionDef) or fn.name != case["function"] or fn.decorator_list:
        raise ValueError(f"Expected one undecorated function at {url}")
    # Only these pinned definitions are executed. Never import a project module.
    return compile(tree, url, "exec"), case["guard"] - first + 1


def observation(case, code, guard_line, n):
    scope = {"__builtins__": {
        "len": len, "enumerate": enumerate, "sorted": sorted, "set": set,
        "list": list, "isinstance": isinstance, "bytes": bytes, "int": int,
    }, "LATEST": "latest"}
    exec(code, scope)
    fn = scope[case["function"]]
    entry = []
    name = case["record"]

    def trace(frame, event, arg):
        if frame.f_code is fn.__code__:
            if event == "line" and frame.f_lineno == guard_line:
                entry.append(True)
            return trace
        return None

    previous = sys.gettrace()
    sys.settrace(trace)
    try:
        output = {"return": ADAPTERS[name](fn, n, scope)}
    except EXPECTED_ERRORS.get(name, ()) as exc:
        output = {"exception": type(exc).__name__}
    finally:
        sys.settrace(previous)
    # Convert tuples to JSON arrays without stringifying any objects.
    return json.loads(json.dumps(output)), bool(entry)


def run_case(case, row, cache, download):
    if (case["project"], case["after"]["commit"], case["guard"] + 1) != (
            row["project_name"], row["commit"], int(row["line_changed"])):
        raise ValueError(f"Record mismatch: {case['record']}")
    results = {}
    start, end = case["domain"]
    for side in ("before", "after"):
        code, guard = source(case, side, row, cache, download)
        results[side] = [observation(case, code, guard, n) for n in range(start, end + 1)]
    differences = []
    for n, ((left, _), (right, _)) in enumerate(zip(results["before"], results["after"]), start):
        if left != right:
            differences.append(dict(n=n, before=left, after=right))
    out = dict(record=case["record"], differences=differences)
    a, b = (GUARD.fullmatch(row["line_" + side]) for side in ("before", "after"))
    if a[2] != b[2]:
        raise ValueError("Expected only a literal change")
    out["comparison"] = a[2]
    out["thresholds"] = [int(a[3]), int(b[3])]
    for side, rows in results.items():
        data = json.dumps([x for x, _ in rows], sort_keys=True, separators=(",", ":")).encode()
        out[side] = dict(
            outputs_sha256=hashlib.sha256(data).hexdigest(),
            guard_visits=[n for n, (_, entered) in enumerate(rows, start) if entered],
        )
    return out


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("cache", type=Path, help="directory outside the repository")
    parser.add_argument("--download", action="store_true", help="fetch missing public files")
    parser.add_argument("--write", action="store_true", help="replace recorded observations")
    args = parser.parse_args()
    data = cached(args.cache / "pysstubs.csv", CSV_URL, CSV_SHA, args.download)
    records = screen(data)
    if {c["record"] for c in SOURCES} != set(ADAPTERS):
        raise ValueError("Unexpected project set")
    observations = []
    for case in SOURCES:
        result = run_case(case, records[case["record"]], args.cache, args.download)
        print(case["record"], case["project"], [x["n"] for x in result["differences"]])
        observations.append(result)
    content = (json.dumps(observations, separators=(",", ":"), sort_keys=True) + "\n").encode()
    path = BASE / "observations.json"
    if args.write:
        path.write_bytes(content)
    elif content != path.read_bytes():
        raise SystemExit("Recorded output or guard visits differ. Inspect before updating.")
    print("Verified", len(observations), "function pairs")


if __name__ == "__main__":
    main()
