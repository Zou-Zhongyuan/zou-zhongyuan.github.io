"""Verify the checked-in summaries without obtaining or executing upstream code."""
import json
import re
from collections import Counter


def verify(data, pins, here, artifacts):
    def check(condition, message):
        if not condition:
            raise ValueError(message)

    def sha(value):
        return re.fullmatch("[0-9a-f]{64}", value)

    def observations(key, side):
        if key == "GCViewer":
            tied = "1\t2.0\t2.0" if side == "parent" else "2\t2.0\t1.0"
            return {-1: ["-1\t1\t2.0\t2.0"], 0: ["0\t" + tied], 1: ["1\t2\t3.0\t1.5"]}
        if key == "Jackson":
            tied = "java.lang.ArrayIndexOutOfBoundsException" if side == "parent" else "null"
            return {1: ["1\tsecond-map"], 2: ["2\t" + tied], 3: ["3\tnull"]}
        rows = {}
        for width, size in [(5, 1), (6, 1), (7, 589)]:
            result = "EST" if width == 5 or side == "change" else "null"
            rows[width] = [f"widths\t{{{width}={size}}}",
                           f"America/New_York\t{width}\tEST\t{result}\t{result}"]
        return rows

    expected = {
        # Executions, distinct IDs, failures in parent, report files, compile counts.
        "GCViewer": (57, 57, 1, 1, [79, 25]),
        "Jackson": (1239, 1239, 0, 237, [373, 280]),
        "Joda": (4157, 4156, 21, 1, [166, 157]),
    }
    edits = json.loads((here.parents[1] / "corpus/edits.json").read_bytes())
    rows = {str(r[0]): r[1:] for r in edits["sstubsLarge"]["records"]}
    check(len(rows) == 1104, "Wrong transfer corpus")
    check(set(data) == set(pins["projects"]) == set(expected) | {"CommonsLang"}, "Project list")
    check(Counter(p.rsplit(".", 1)[1] for p, _ in artifacts) == {"jar": 209, "pom": 386},
          "Artifact counts")
    check(len(dict(artifacts)) == len(artifacts) and all(sha(h) for _, h in artifacts), "Lock")
    check(all(sha(t["sha256"]) and t["url"].startswith("https://")
              for t in pins["tools"].values()), "Toolchain")
    for key, project in pins["projects"].items():
        name = project["project"].replace("/", ".").casefold()
        old, new = project["expressions"]
        for site in project["sites"]:
            label, commit, op1, op2 = rows[site]
            check((name, project["change"]["commit"]) == (label, commit)
                  and old.replace(" " + op1 + " ", " " + op2 + " ") == new, site)
        for side in ("parent", "change"):
            ref = project[side]
            url = "https://codeload.github.com/" + project["project"] + "/tar.gz/" + ref["commit"]
            check(re.fullmatch("[a-f0-9]{40}", ref["commit"]) and ref["url"] == url
                  and sha(ref["source_sha256"]) and sha(ref["sha256"]), "Source pins")
            run = data[key][side]
            if key == "CommonsLang":
                check(run == {"exit": 1, "tests": None,
                              "compile_error": "no suitable method found for format(long,String,boolean)"},
                      "Missing compile failure")
                continue
            n, distinct, before, reports, counts = expected[key]
            fail = before if side == "parent" else 0
            check([run[k] for k in ("tests", "distinct_ids", "failures", "reports", "compile_counts")]
                  == [n, distinct, fail, reports, counts], key + " native test counts")
            check(run["errors"] == run["skipped"] == 0 and run["exit"] == int(bool(fail))
                  and len(run["failed"]) == fail and sha(run["test_ids_sha256"])
                  and run["test_ids_sha256"] == data[key]["parent"]["test_ids_sha256"],
                  key + " native test IDs")
            if key == "GCViewer" and fail:
                check(run["failed"][0][0].endswith("#testG1GcVerbose"), "Wrong native failure")
            lines = list(project["sites"].values())
            probes = [{"input": n, "stdout": stdout, "lines": lines}
                      for n, stdout in observations(key, side).items()]
            check(run["probes"] == probes, key + " outputs or breakpoint hits")
        if key in expected:
            print(f"{key}: {expected[key][0]} executions per revision, "
                  f"{expected[key][2]} to 0 failures, six API traces checked")
    print("Verified Maven lock, corpus identities and two Commons Lang compile failures.")


if __name__ == "__main__":
    from replay import HERE, PINS, RESULTS, inventory
    verify(json.loads(RESULTS.read_bytes()), PINS, HERE, list(inventory()))
