# Project-level checks on historical revisions

[Python setup, original suite results and API checks](python/) · [Java builds, API outputs and breakpoint records](java/) · [Interactive comparison](https://zou-zhongyuan.github.io/labs/boundary/#projects)

The earlier [function study](../field/) isolates enclosing Python bodies. The [Java corpus study](../corpus/) compares truth tables. Here we test whether selected observations survive full project contexts. This is a retrospective selection for feasibility and diagnostic value. It cannot estimate a population hit rate. The cases overlap with the earlier datasets.

| Source project | Scope per revision | Failures, parent → change | Independent comparison |
| --- | --- | --- | --- |
| Django REST framework | 733 test executions | 3 → 2 | Single form value becomes a singleton list instead of an empty list |
| Sphinx | 591 started tests | 1 → 1 | The checker removes warnings for lengths 91–95 |
| GCViewer | 57 test executions | 1 → 0 | Including a zero interval halves the example mean |
| Jackson Databind | 1,239 test executions | 0 → 0 | Access at the parameter count changes from exception to null |
| Joda-Time | 4,157 executions, 4,156 distinct test IDs | 21 → 0 | Widths six and seven yield EST where the parent yielded null |
| Twisted | Only the bounce module, three tests | 0 → 0 | Body differences change from 0/100 at offset zero to 100/100 at offset one |
| Commons Lang | Compiler rejection on both revisions | No tests | Missing three-argument format overload |

The first five rows use each project's configured unit-test entry point on complete archives. All ten invocations reached test reports. Python required compatibility measures and both projects had persistent failures. Sphinx reported 15 skipped tests plus one module setup skip. Jackson excluded 20 files under its original project configuration and used a release in place of a missing dependency snapshot. Joda-Time changes four related sites in one commit. The measured Java paths include 18 project, revision and input combinations verified by debugger line hits. These counts do not imply independent defects. Twisted is a module-only sensitivity analysis. The changed file offset exposes a possible co-change, independently of the edited length guard.

From the portfolio repository root, verify the recorded measurements with Python 3.12 or newer. These commands check the archived observations. The linked subdirectories describe separate full reruns, including downloads, checksums, dependency versions, native failure identities and host requirements.

```sh
python3 -B labs/boundary/projects/python/check.py
python3 -B labs/boundary/projects/java/verify.py
python3 -B labs/boundary/sync.py --check
```
