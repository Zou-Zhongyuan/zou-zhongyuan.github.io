"""Export sufficient statistics for the offline interactive checkout study."""

import argparse
import json
from hashlib import sha256
from pathlib import Path

DEST = Path(__file__).with_name("research.js")


def observation(row, mode):
    source, code, *version = row
    if mode == "class":
        return source, code
    if mode == "status":
        return code
    if mode == "receipt":
        return code, *version
    if mode == "executed":
        return source == "run"
    raise ValueError(mode)


def retry_data(root):
    """Join the loopback delivery logs to the matched ambiguity analysis."""
    payments = json.loads((root / "payments/results.json").read_bytes())
    rows = payments["rows"]
    ambiguity = json.loads((root / "retry/ambiguity.json").read_bytes())
    reports = json.loads((root / "retry/reports.json").read_bytes())
    clients = {}
    for sdk, package in (("stripe", "stripe"), ("square", "squareup")):
        episodes = [r for r in rows if r["design"][1] == sdk]
        group = [r for r in episodes if r["design"][2] == 2 and r["design"][4] == "stable"]
        metrics = ambiguity[sdk]
        if len(group) != metrics["total"]:
            raise ValueError("Inconsistent SDK sample")
        cases = {(r["design"][3], r["design"][5]): r for r in group}
        examples = []
        records = {(r["schedule"], r["policy"]): r for r in metrics["persistent_503"]}
        for key in (("503_before_all", "remember"), ("503_after_all", "remember"),
                    ("503_after_all", "ignore")):
            record, row = records[key], cases[key]
            steps = row["posts"]
            if (record["responses"] != [503, 503, 503]
                    or record["responses"] != [p["response"] for p in steps]
                    or record["effects"] != steps[-1]["effects"]):
                raise ValueError("SDK transcript does not match the ambiguity analysis")
            examples.append([p["effects"] for p in steps])
        clients[sdk] = {
            "version": payments["versions"][package],
            "posts": sum(len(r["posts"]) for r in episodes),
            "steps": examples,
            "total": metrics["total"],
            "pairs": metrics["different_effect_pairs"],
            "lost": {key: value["different_effect_pairs_lost"] for key, value in metrics["views"].items()},
            "traces": {case: [p["response"] for p in cases[case, "remember"]["posts"]]
                       for case in ("400", "409", "429", "drop_after", "503_after")},
        }
    return {
        "clients": clients,
        "episodes": len(rows),
        "calls": sum(len(r["calls"]) for r in rows),
        "posts": sum(c["posts"] for c in clients.values()),
        "gocardless": {k: [r["zero_retry_pct"], r["max_one_pct"]]
                       for k, r in reports["gocardless_first_pair"].items()},
        "cfpb": [r["success_pct"] for r in reports["cfpb_request_outcomes"]],
    }


def compact(root):
    report = json.loads((root / "external/results.json").read_bytes())
    graph = (root / "results/histories.json").read_bytes()
    if sha256(graph).hexdigest() != report["sha256"]["histories.json"]:
        raise ValueError("Checkout graph no longer matches the external report")
    bundle = DEST.with_name("data.js").read_text(encoding="utf-8")
    local = json.JSONDecoder().raw_decode(bundle.split("const CHECKOUT = ", 1)[1])[0]
    if local["histories"] != json.loads(graph):
        raise ValueError("Refresh the local Checkout bundle before joining the research data")

    # Keep the equivalence classes of the measured observations. At each probe
    # we only need to know if two responses differ, never their original values.
    signatures = []
    profiles = {}
    for key, profile in sorted(report["profiles"].items()):
        designs = {}
        for mode, metrics in sorted(profile["projections"].items()):
            codes = {}
            signature = ""
            for row in profile["matrix"]:
                value = observation(row, mode)
                signature += codes.setdefault(value, chr(65 + len(codes)))
            if len(signature) != 46 * 18:
                raise ValueError("Expected 46 histories and 18 probes")
            if signature not in signatures:
                signatures.append(signature)
            designs[mode] = {"index": signatures.index(signature),
                             "max": metrics["separable"], "min": metrics["minimum_to_all"],
                             "example": metrics["example"]}
        profiles[key] = {
            "views": designs,
            "controls": {case: obs[-1] for case, obs in profile["cases"].items()},
        }

    records = json.loads((root / "evidence/records.json").read_bytes())
    budget = json.loads((root / "evidence/probes.json").read_bytes())
    curves = {
        mode: {"min": data["min_for_ceiling"], "best": [r["best"] for r in data["curve"]],
               "seven": data["curve"][7]}
        for mode, data in budget.items() if mode != "pairs"
    }
    plans = json.loads((root / "retry/plans.json").read_bytes())
    adaptive = {}
    for key in ("aws_validated", "aws_default"):
        groups = plans[key].values()
        if not all(g["observable_classes"] == g["histories"] for g in groups):
            raise ValueError("Incomplete history identification")
        adaptive[key] = max(g["adaptive"] for g in groups)
    return {"profiles": profiles, "signatures": signatures, "records": records, "curves": curves,
            "retries": retry_data(root), "adaptive": adaptive}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--checkout", type=Path, required=True, help="Path to campus-checkout-workflow")
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    payload = json.dumps(compact(args.checkout), sort_keys=True, separators=(",", ":"))
    output = ("// Generated by sync.py from the checkout study.\nconst RESEARCH = " + payload + ";\n").encode()
    if args.check:
        if DEST.read_bytes() != output:
            raise SystemExit("Refresh labs/checkout/research.js with sync.py after reviewing the data.")
    else:
        DEST.write_bytes(output)
