# What does 49, 50, 51 miss?

[Interactive experiment](https://zou-zhongyuan.github.io/labs/boundary/) · [Policy](boundary_check.py) · [Mutation engine](experiment.py) · [Results](results.json) · [Independent checks](test_experiment.py)

<p align="center">
  <a href="https://zou-zhongyuan.github.io/labs/boundary/film/">
    <picture>
      <source media="(prefers-reduced-motion: reduce)" srcset="./film/poster.jpg">
      <img src="./film/preview.webp" alt="Boundary Atlas · 22-second project film. Select to play with sound." width="800">
    </picture>
  </a>
  <br>
  <a href="https://zou-zhongyuan.github.io/labs/boundary/film/"><strong>▶ Watch Boundary Atlas · 00:22</strong></a> &nbsp;·&nbsp; <a href="https://zou-zhongyuan.github.io/labs/boundary/film/boundary.mp4">MP4 · 1080p</a>
</p>

For a batch export limit of 50, the three upper probes detect **26 of 29 distinct faulty behaviors** when a test checks every output. All three survivors change the lower bound. Moving the probe at 49 to 1 raises the score to **28/29** at the same cost. Adding 0 then covers the final class. This conclusion depends on which faults we model.

[![Detected classes for three sets of inputs, with full and permission-only assertions](scores.svg)](https://zou-zhongyuan.github.io/labs/boundary/)

## What changes in a complete project?

We ran the configured native unit-test suites on **two revisions each of five projects**, then compared additional inputs in the same project contexts. The native Jackson suite passed 1,239 executions on both revisions. On a two-argument constructor, querying annotations at index 2 nevertheless changed from an exception to null. Breakpoints confirmed the edited line executed. In Django REST framework, one relevant test improved while two unrelated failures persisted. The comparison keeps unsuccessful builds and incomplete runs visible.

[All seven attempted cases and their scope](projects/) · [Python source and adapters](projects/python/) · [Java toolchain and debugger records](projects/java/)

## Does the optimum transfer?

[Historical executions](field/) · [Cross-project selection](corpus/TRANSFER.md) · [Java operator study](corpus/) · [Related work](RELATED_WORK.md)

We replayed **12 pairs of historical functions from 11 Python projects**, with 1,014 matched inputs and deterministic substitutes for dependencies. Ten pairs produced a visible difference. The two negative results remain in the study. Among the nine pairs sharing the full 0…100 domain, fixed 49, 50, 51 distinguished zero. The model optimum distinguished six. A window around the known edited comparison in the parent revision distinguished eight at the same input budget, with additional location information. When a triple was selected on other projects, the first training optimum distinguished six, below seven for the simple 0, 1, 2 baseline.

A second, independent analysis compares operator truth tables for mined Java changes. A two-position rule selected on 30 development projects separated 1,001 of 1,104 changes across 168 other project labels. The alternative equality pair separated 1,013, reversing the development ranking. This measures predicate sensitivity without executing Java programs. Each linked directory documents the data, checksums, assumptions, analysis and replication commands.

## Reproduce

From the repository root, with Python 3.10+ and its standard library, run

```sh
python3 -B labs/boundary/experiment.py --check
python3 -B -m unittest discover -s labs/boundary -v
```

The first command recomputes the artifact in memory and requires a byte-for-byte match. Omit `--check` to regenerate it. The second command checks the public API, reconstructs mutation vectors, directly enumerates all 166,650 three-input suites under both assertion modes, and cross-checks every budget against closed forms. No sampling, service or secret is required.

## Experimental design

The public function `export_status(count)` accepts nonnegative Python integers. A request is allowed for counts 1 through 50 inclusive. The result gives permission, the number of slots left for an allowed request (zero otherwise), and whether the count is exactly 50. Negative counts and other types, including booleans, raise `ValueError`. We test this validation separately. The scored domain contains the **101 integers from 0 through 100**.

Two questions motivate the design.

1. How much does moving the inputs change detection at a fixed test budget?
2. How much information do we lose if the test checks only permission?

We use the upper accepted endpoint and its neighbors, or the neighbors around both accepted endpoints. These names describe the chosen probes. A formal boundary value analysis can also identify endpoints of adjacent rejected partitions. See [Hamburg and Roman on boundary selection](https://istqb.org/wp-content/uploads/2025/10/Boundary-Value-Analysis-white-paper.pdf).

### Fault model

[Mutation testing](https://doi.org/10.1109/TSE.2010.62) supplies controlled faults. The engine compiles **31 first-order source edits**, each at one unique site in the local policy. It compares every resulting output to an independent piecewise specification. The unchanged program, the public wrapper at 50, and three equivalent rewrites serve as controls.

| IDs | Edited site | Alternatives |
| --- | --- | --- |
| L1–L7 | Lower predicate `count >= 1` | Each other comparison operator, then threshold −1 or +1 |
| U1–U7 | Upper predicate `count <= limit` | Same rule |
| F1–F7 | Full flag `count == limit` | Same rule |
| R1–R6 | Accepted remainder `limit - count` | Add, multiply, keep either operand, subtract or add one slot |
| R7–R10 | Remainder branch | Invert the guard, always compute, always zero, return one on rejection |

The order of comparison operators is `<`, `<=`, `==`, `!=`, `>=`, `>`, skipping the original. We exclude a candidate if its entire result vector matches the reference. No candidate is excluded on the main domain. Two pairs share complete output vectors. L7 duplicates L5 and U6 duplicates U1. Counting each vector once gives 29 classes.

For each class and assertion mode, its **detection set** contains inputs where the observed output differs from the reference. Distinct vectors can share a detection set. For example, adding and multiplying instead of subtracting both change all allowed outputs, with different wrong values. We use the same 29 classes in both modes to isolate the effect of changing assertions.

## Results at limit 50

Both observed columns count classes out of 29. Each random column gives the expected number detected by a uniform subset of the same size drawn without replacement.

| Inputs | Budget | Full tuple | Random, full | Permission only | Random, permission |
| --- | ---: | ---: | ---: | ---: | ---: |
| 49, 50, 51 | 3 | 26 | 20.0594 | 9 | 6.5522 |
| 1, 50, 51 | 3 | 28 | 20.0594 | 11 | 6.5522 |
| 0, 1, 50, 51 | 4 | 29 | 21.2992 | 12 | 6.9298 |
| 0, 1, 2, 49, 50, 51 | 6 | 29 | 22.3320 | 12 | 7.2820 |

Only **244 of 166,650** three-input subsets reach 26 or more with full assertions. The unique best triple is {1, 50, 51}. Permission alone can expose at most 12 classes even with all 101 inputs, since the F and R edits leave permission unchanged.

**What escapes the original triple?** L4 substitutes `count != 1` and changes permission at 0 and 1. L5 substitutes `count > 1` and rejects 1. L6 substitutes `count >= 0` and accepts 0. For example, L6 returns `(True, 50, False)` at 0, where the reference gives `(False, 0, False)`.

**Sensitivity to weighting.** Retaining all edits gives the original triple 27/31. Counting each distinct nonempty full-tuple detection set once gives 18/21. The main 26/29 measure weights distinct outputs equally. None of these weightings estimates real fault prevalence.

### Exact baseline

Write $D$ for the domain, $N=|D|$, $K_j$ for the detection set of class $j$, and $k$ for the budget. A uniformly selected suite misses class $j$ exactly when all $k$ inputs fall outside $K_j$. Linearity of expectation gives

$$
\mathbb{E}[\text{classes detected}]=\sum_j\left(1-\frac{\binom{N-|K_j|}{k}}{\binom{N}{k}}\right).
$$

For the entire distribution, the engine represents the classes exposed by an input as a bit mask. Start with one empty subset at budget zero. For every new input, retain each previous subset and count its extension in the next budget under the union of masks. Descending budget order prevents input reuse. Grouping mask counts by population count gives the score histogram. Every row must sum to $\binom{N}{k}$. An independent search keeps the shortest, lexicographically first suite for each reachable union.

### Why four inputs are necessary and sufficient

**Proposition.** Let the integer limit be $L\ge 2$ and the domain be $0,\ldots,M$ with $M\ge L+1$. For exactly the edits above, a full-tuple suite detects every faulty behavior if and only if it contains $B=\{0,1,L,L+1\}$. Permission-only tests need the same four inputs to detect every permission-changing behavior.

**Necessity.** Each of the following edits changes the permission bit at exactly one input. Omitting that input hides the fault, even under full assertions.

| Edit | Replacement | Only distinguishing input |
| --- | --- | ---: |
| L6 | `count >= 0` | 0 |
| L5 | `count > 1` | 1 |
| U1 | `count < limit` | $L$ |
| U7 | `count <= limit + 1` | $L+1$ |

**Sufficiency.** The table assigns a witness in $B$ to every edit, before merging duplicate behaviors.

| Edits | Input | Reason |
| --- | ---: | --- |
| L1, L2, L4, L6 | 0 | The lower predicate accepts zero |
| L3 | $L$ | Equality to 1 excludes the upper endpoint |
| L5, L7 | 1 | The first allowed count is rejected |
| U1, U3, U6 | $L$ | The upper predicate excludes the limit |
| U2, U4, U5 | 1 | The upper predicate excludes 1 for every $L\ge 2$ |
| U7 | $L+1$ | The first excessive count is accepted |
| F1, F3, F5, F6, F7 | $L$ | The flag is false at the limit |
| F2 | 1 | The flag is true before the limit |
| F4 | $L+1$ | The flag is true beyond the limit |
| R1–R6 | $L$ | The six remainders are $2L,L^2,L,L,-1,1$ instead of zero |
| R7, R8, R10 | 0 | A rejected request reports a nonzero remainder |
| R9 | 1 | The expected remainder $L-1$ is positive |

Thus $B$ is the unique smallest adequate suite. Restricting the table to L and U proves the permission-only claim. For $k\ge4$ exactly $\binom{N-4}{k-4}$ subsets contain $B$. At the default limit that gives **one of 4,082,925** four-input subsets. These are finite combinatorial counts.

**Corollary for a three-input budget.** Under full assertions, $\{1,L,L+1\}$ uniquely maximizes the number of classes detected. It misses only L6. In the table above, the other edits witnessed at 0 have alternative witnesses at 1 (L1, L4), $L$ (L2), or $L+1$ (R7, R8, R10).

Any triple containing an input outside $B$ misses at least two of the four singleton witnesses. Among triples inside $B$, dropping 1 hides both L5 and R9, and dropping $L+1$ hides U7 and F4. Dropping $L$ hides U1 and F6 for $L\ge3$. At $L=2$ it hides U1 and R4, since returning the accepted count gives the right remainder at 1. Each pair includes one permission-changing edit and one that preserves permission, so they remain distinct after merging equal output vectors.

### Sensitivity and a counterexample

The artifact reruns the experiment at eight limits from 2 to 250 with $M=2L$, then at six additional domain widths for $L=50$. Each setting recomputes equivalence classes. At $L=50$, increasing $M$ from 100 to 500 reduces the random three-probe expectation from 20.0594 to 12.5683 out of 29. The four required probes remain unchanged. With $M=51$, two full-flag edits coincide on the shortened upper tail and the class count falls to 28.

**A fault outside this family makes 49 indispensable.** Suppose a display hides any remaining allowance below two slots. At limit 50, this changes the result only at 49. The four-point suite misses it, while the original triple catches it. The test suite includes this constructed counterexample separately. The optimum depends on the operator set and observable fields. A single pure function, injected first-order faults and uniformly sampled counts provide no estimate of field failure rates. [Just et al. examine the relationship between mutants and real faults on multiple systems](https://homes.cs.washington.edu/~rjust/publ/JustJIEHF2014b-abstract.html).

## Reading the artifact

In [results.json](results.json), `reference[x]` is the expected tuple. Each `mutants[].diffs` maps decimal input keys to changed tuples only. An absent key means agreement. Compare component zero alone for `allowed`. The exact integer counts in `modes[mode].random[k]` are decimal strings so browsers can preserve them beyond 53 bits. The histogram maps scores to frequencies. `all` counts suites reaching the **mode-specific** ceiling of 29 or 12, and `p_full` divides that count by `total`. Reported probabilities and expectations are floating-point ratios of integer counts. The `sensitivity` records use full assertions.
