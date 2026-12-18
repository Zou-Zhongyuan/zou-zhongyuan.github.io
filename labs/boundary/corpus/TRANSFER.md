# Can three input lengths learned from other projects expose a change?

Across eight held-out repositories, selecting the first triple that maximized training hits distinguished **6 of 9 historical function pairs**. The fixed triple **0, 1, 2** distinguished **7 of 9**. A window around each known edited comparison distinguished **8 of 9**. The last strategy uses extra information about where to test. All three cost 27 paired probes at evaluation time.

This is a **post hoc** analysis of the [historical replay](../field/README.md). The sample, the low-end baseline and the lexicographic tie rule were available for consideration after examining the observations. Grouping prevents observations from the same repository entering training and test in one fold. It cannot undo that prior inspection.

[Fold results](transfer.json) · [Selection algorithm](transfer.py) · [Independent checks](test_transfer.py) · [Source pins](../field/sources.json) · [Observed response differences](../field/observations.json)

## Design

Keep the nine pairs whose two revisions accept the full input domain of 0 through 100 under the replay fixtures. Each pair has a set of lengths at which the recorded responses differ. A triple scores one hit per pair whose set it intersects, even if several inputs expose the difference. An empty set scores zero and stays in the denominator.

For each repository, hold out **all** its pairs. Coconut contributes two pairs and each other repository contributes one. Enumerate all 166,650 subsets of three distinct lengths. Score each subset on the training pairs with equal weight per pair. Freeze the lexicographically first maximizing triple, then evaluate it on the held-out repository. The selection procedure reads neither held-out differences nor changed literals. This differs from the [omission ranges](../field/README.md#results-on-the-common-domain), which keep the original policies fixed as projects are removed.

As a sensitivity analysis, evaluate every training optimum on the held-out project. The mean gives each tied triple equal weight **within its fold**. Sum those means to get expected pair hits. For project rates, divide each fold's hits by its held-out pair count before averaging the eight rates. The minimum and maximum sum the corresponding per-fold extremes. Reaching the maximum by choosing among ties using test outcomes would require hindsight. None of these ranges are confidence intervals.

## What transferred?

| Three inputs per pair | Pair hits | Pair rate | Mean project rate |
| --- | ---: | ---: | ---: |
| First training optimum | 6 | 66.67% | 62.50% |
| Worst tied choice per fold | 6 | 66.67% | 62.50% |
| Uniform choice among training optima | 6.061 expected | 67.34% | 63.26% |
| Best tied choice per fold | 8 | 88.89% | 87.50% |
| Fixed 49, 50, 51 | 0 | 0.00% | 0.00% |
| Fixed 1, 50, 51 | 6 | 66.67% | 62.50% |
| Fixed 0, 1, 2 | 7 | 77.78% | 75.00% |
| Window at the known parent literal | 8 | 88.89% | 87.50% |

The first two fixed suites come from the [export example](../README.md). The low-end control exercises empty, singleton and two-element inputs. The local window starts at the parent literal minus one, shifted into 0…98 so that all three consecutive inputs fit. It requires the location of the changed guard, even though it uses only the older literal. Each evaluated policy requires 54 calls across two revisions. The comparison reuses the exhaustive replay and excludes training costs, localization and fixture construction from this budget.

## Where ties matter

| Held-out project | Best training hits | Tied triples | First triple | First test hits | Test hits across ties, min / mean / max |
| --- | ---: | ---: | --- | ---: | --- |
| Pokémon Go Bot | 7/8 | 5 | 1, 2, 91 | 1/1 | 1 / 1 / 1 |
| Buildbot | 7/8 | 5 | 1, 2, 91 | 1/1 | 1 / 1 / 1 |
| Django REST framework | 7/8 | 5 | 1, 2, 91 | 1/1 | 1 / 1 / 1 |
| Coconut | 6/7 | 5 | 1, 2, 91 | 2/2 | 2 / 2 / 2 |
| mypy | 7/8 | 485 | 0, 1, 91 | 0/1 | 0 / 0.01031 / 1 |
| Read the Docs | 8/8 | 5 | 1, 2, 91 | 0/1 | 0 / 0 / 0 |
| Sphinx | 7/8 | 99 | 0, 1, 2 | 0/1 | 0 / 0.05051 / 1 |
| Zulip | 7/8 | 5 | 1, 2, 91 | 1/1 | 1 / 1 / 1 |

**mypy** differs only at length 2. With mypy absent, training requires 1 and at least one length in 91…95. This leaves C(100, 2) − C(95, 2) = 485 optima. Only five include 2. **Sphinx** differs at lengths 91…95. With Sphinx absent, training requires 1 and 2 and leaves 99 choices for the third length. Five expose the Sphinx change. Together these folds explain the exact expectation of 6 + 5/485 + 5/99 hits. **Read the Docs** has no recorded difference anywhere in the domain. An earlier return bypasses the changed test at length 1.

The five triples that hit eight pairs when fitted on the entire sample all contain 1, 2 and one length in 91…95. Withholding the only project that needs a particular length removes the incentive to select it. Six pairs already differ at length 1. This concentration explains why a simple low-end baseline performs well here.

## Interpretation and replication

This analysis measures response differences in extracted functions. The selected changes include policy revisions, and length has different meanings across fixtures. Eight projects with overlapping training sets offer little evidence about unseen systems. The results support a specific failure mechanism for transferring absolute lengths. They cannot establish a general ranking of test generators or a rate of production defect detection.

Run from the repository root with Python 3.10 or newer. Both checks work offline with the standard library.

```sh
python3 -B labs/boundary/corpus/transfer.py --check
python3 -B -m unittest discover -s labs/boundary/corpus -v
```

Omit `--check` to regenerate the small JSON report. The tests independently recompute training scores from the [field analysis](../field/results.json) by subtracting each repository's contributions from direct set intersections. They also alter both Coconut observations to verify that changing held-out data leaves the selected triple unchanged.
