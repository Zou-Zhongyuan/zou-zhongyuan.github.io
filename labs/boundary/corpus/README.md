# Do relative boundary probes transfer between Java projects?

[Selection and analysis](java.py) · [Derived row index](edits.json) · [All scores](java.json) · [Synthetic weighting](weights.json) · [Leave-one-project-out Python comparison](TRANSFER.md)

We ask whether two *relative positions* chosen in a development collection still separate edited predicates in other projects. This is a retrospective, exploratory analysis. The Java observations are **truth-table comparisons**, separate from [executions of historical Python functions](../field/). No Java application or test suite ran here.

## Data and selection

R.-M. Karampatsis and C. Sutton, [ManySStuBs4J](https://doi.org/10.5281/zenodo.3653444), [MSR 2020](https://doi.org/10.1145/3379597.3387491), [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). The original heuristic uses commit information and syntax to identify candidate fixes. A recorded change need not be a defect. The derived index retains zero-based source record, case-folded project name, commit, old operator and new operator. Raw files and code snippets are excluded.

| Sequential filter | Development, sstubs | Transfer, sstubsLarge |
| --- | ---: | ---: |
| All rows | 10,231 | 63,923 |
| CHANGE_OPERATOR rows | 275 | 2,241 |
| Remove overlaps with any development project or commit | 0 | 336 |
| Remove common test paths | 22 | 45 |
| Remove rows outside grammar | 108 | 756 |
| Retain distinct sites | 145 | 1,104 |
| Retained projects / commits | 30 / 98 | 168 / 567 |

All 84 project labels and all commit IDs in the smaller file are reserved, including discarded rows. Deduplication uses project, commit, path and start offset. Test directories and filenames ending in Test.java or Tests.java are detected by convention. The grammar in java.py takes a single space-delimited comparison with identical operand strings. Both operators belong to the six usual comparisons and at least one is ordered. This parser uses no type or build information. Forks, renames, unconventional test layouts and shared code remain possible.

## Two-probe choice and transfer

Assume a total order. Represent the left operand as below (−1), equal to (0) or above (+1) the right operand. Each trial asks whether at least one sampled relation changes truth value between operators. For example, replacing less-than by less-than-or-equal changes only equality. This encoding assumes the relation can be supplied. Floating-point NaNs, exceptions, side effects, control flow, infeasible values and downstream assertions are outside the abstraction.

Choose between {−1,0} and {0,+1} by mean within-project hit fraction in development, giving each project equal weight. Resolve exact ties to the left. We did not preregister this choice. It selects {0,+1}. We also compare the two flanks, equality alone and the complete sign domain.

| Relations | Development sites | Development macro | Transfer sites | Transfer macro |
| --- | ---: | ---: | ---: | ---: |
| 0 | 119 | .8152 | 821 | .7240 |
| −1, +1 | 37 | .3241 | 366 | .3469 |
| −1, 0 | 139 | .9087 | 1,013 | .9311 |
| 0, +1 | 140 | .9673 | 1,001 | .8997 |
| −1, 0, +1 | 145 | 1 | 1,104 | 1 |

For each comparator, form one difference per transfer project and resample **projects** in pairs with replacement, 168 draws per replicate, 10,000 replicates with seed 493051. The two reported percentile endpoints use sorted ranks 250 and 9,750. These descriptive intervals address composition of the observed collection. They cannot correct selection bias or establish representativeness.

- Selected pair minus flanks gives +.5529 [ .4636, .6357 ]. Project wins, ties and losses are 122, 34 and 12.
- Selected pair minus the other equality pair gives −.0314 [ −.0843, .0216 ]. Project wins, ties and losses are 17, 122 and 29. The development ranking reverses. The data give little basis to prefer a universal side.
- Counting one instance per project, commit and operator transition leaves 788 units. Selected, flanks and alternative separate 700, 286 and 728 respectively.
- A strong local comparator takes both sides of the parent cut, {−1,0} for less-than or greater-than-or-equal and {0,+1} for greater-than or less-than-or-equal. On 927 eligible sites this separates 903 versus 910 for the selected pair. Using the later cut requires future information and scores 893 versus 977 on 1,063 eligible sites.

The shortfall of the flanks can be derived directly. The only switches visible exclusively at equality are changes of strictness while keeping direction. In the transfer file these occur 168 and 78 times in the two less-than directions, and 320 and 172 times in the two greater-than directions. Their sum is 738, exactly 1,104 minus 366. Omitting the negative sign misses 103 changes, omitting the positive sign misses 91. These singleton counts explain the two-point ranking at site level.

Every distinct operator has a distinct three-entry truth vector. The perfect three-probe result is therefore structural. Rates measure the composition of the mined operator changes. They do not estimate percentages of detected application defects.

## Recompute

From the site root, use Python 3.10+ with the standard library. The first four commands run offline.

```sh
python3 -B labs/boundary/corpus/java.py --check
python3 -B labs/boundary/corpus/weights.py --check
python3 -B labs/boundary/corpus/transfer.py --check
python3 -B -m unittest discover -s labs/boundary/corpus -v
mkdir -p ../java-input
for f in sstubs sstubsLarge; do
  curl -fL --retry 3 "https://zenodo.org/records/3653444/files/$f" -o "../java-input/$f"
done
python3 -B labs/boundary/corpus/java.py --data ../java-input --check
```

The last command verifies both archive digests and regenerates the row index before comparing results. The [weighting script](weights.py) independently scores all 166,650 triples from the export model. It counts source edits, output vectors, distinct difference sets and inclusion-minimal difference sets. In this order, 49/50/51 scores 27/31, 26/29, 18/21 and 2/4. Replacing 49 with 1 scores 30/31, 28/29, 20/21 and 3/4. Only the last convention ties four optima. Inclusion-minimal sets preserve complete adequacy, while assigning a different value to partial coverage.
