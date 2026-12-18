# What does an optimal boundary test optimize?

A test can sit next to a threshold, exercise the disputed predicate and still pass. To reveal a change, its effect must reach a value that the test checks. Boundary Atlas separates three choices that affect the answer to “which inputs are best?” They are the assumed location of a transition, the observations available to the test and the weight assigned to each distinguishable behavior.

## Boundary coverage and test budgets

The [ISTQB white paper by Hamburg and Roman](https://istqb.org/wp-content/uploads/2025/10/Boundary-Value-Analysis-white-paper.pdf) defines boundary values with respect to ordered equivalence partitions. For the permission rule, the two internal transitions occur between 0 and 1 and between 50 and 51. The four values bracketing those transitions are a familiar testing choice. The [proof](README.md#why-four-inputs-are-necessary-and-sufficient) gives a reason that **these particular edits** force all four values and that no fifth value is needed. The result is conditional on the operators, domain and observable results.

The names *upper triple* and *both endpoint triples* refer to neighbors of accepted endpoints. Neither name asserts full three-value coverage under the ISTQB definition. For example, 51 is itself a boundary value of a rejected partition. Testing both its neighbors would also exercise 52. The six inputs in the two accepted-endpoint triples omit 52.

| Research | Question or method | Difference in the present study |
| --- | --- | --- |
| Weyuker and Jeng, IEEE TSE (1991), [Analyzing Partition Testing Strategies](https://doi.org/10.1109/32.83906) | Analytical comparisons of random and partition-based testing examine how choices about subdomains affect fault detection. | On the finite export domain the comparator is a uniform subset of distinct integers at a fixed budget. Its exact distribution depends on the domain width. A traffic-weighted population could yield another ranking. |
| Dobslaw, Feldt and Gomes de Oliveira Neto, PeerJ Computer Science (2023), [Automated black-box boundary value detection](https://doi.org/10.7717/peerj-cs.1625) | AutoBVA uses program derivatives to find candidate boundaries from observed behavior without a supplied specification. | Our primary experiment supplies the threshold. The [Java analysis](corpus/java.py) shifts the center to measure sensitivity to localization error. Neither experiment charges a search algorithm for finding the threshold. |
| Guo, Okamura and Dohi, Software Quality Journal (2024), [Optimal test case generation for boundary value analysis](https://doi.org/10.1007/s11219-023-09659-9) | The authors propose boundary coverage distance and compare strategies for minimizing it under random testing. | Here the objective counts distinct faulty behaviors that disagree with a reference at selected inputs. Nearness to a boundary and the ability to distinguish an edit are different objectives. |
| Akbarova et al., ACM TOSEM (2026), [SETBVE: Quality-Diversity–Driven Exploration of Software Boundary Behaviors](https://doi.org/10.1145/3797890) | A quality-diversity search maintains a diverse archive of boundary pairs. The authors evaluate 30 integer-based functions. | Our finite-domain study computes an optimum for a known candidate set. An archive coverage percentage cannot be compared numerically with the fraction of edits detected. |

### The cost of knowing the answer

An exhaustive search over a mutation matrix has access to every mutant outcome. The maximum it returns is a retrospective ceiling under that matrix. It is useful for judging a fixed suite. Deploying the same optimizer on an unfamiliar system would require generating an equivalent matrix and paying for its executions. The three-input budget counts the **selected suite**, excluding the cost of constructing this benchmark.

The [held-out Java comparison](corpus/java.json) chooses an orientation from a development sample and evaluates it on a project-disjoint sample. An orientation selected from the corrected predicate has access to information unavailable before the repair. Its result belongs in a separate retrospective analysis.

## Suite reduction, equivalence and the test oracle

| Research | Evidence or formulation | Consequence for the comparison |
| --- | --- | --- |
| Harrold, Gupta and Soffa, ACM TOSEM (1993), [A methodology for controlling the size of a test suite](https://doi.org/10.1145/152388.152391) | Test-suite reduction relates testing requirements to tests that satisfy them. | Each observable edit defines a requirement. The satisfying inputs form its detection set. A suite covers every requirement exactly when it intersects every nonempty detection set. Four singleton sets certify the lower bound here. |
| Ammann, Delamaro and Offutt, ICST (2014), [Establishing Theoretical Minimal Sets of Mutants](https://doi.org/10.1109/ICST.2014.13) | The paper examines redundancy and minimal mutant sets relative to available tests. | If every input detecting one edit also detects another, covering the first guarantees coverage of the second. Restricting attention to inclusion-minimal detection sets changes which triples tie for best. |
| Kushigian et al., ISSTA (2024), [Equivalent Mutants in the Wild: Identifying and Efficiently Suppressing Equivalent Mutants for Java Programs](https://doi.org/10.1145/3650212.3680310) | The authors analyze equivalent mutants in seven Java projects and evaluate ways to suppress them. | In this study equivalence means agreement on the declared finite domain. Two edits with identical outputs can both differ from the reference. A pair of edits can also share a detection set while producing different wrong values. |
| Schuler and Zeller, STVR (2013), [Checked coverage: an indicator for oracle quality](https://doi.org/10.1002/stvr.1497) | Dynamic slicing identifies executed computations that influence an oracle. The study examines seven projects. | We hold the executions fixed and change the return fields compared. The change in detection is measured directly. No statement-level slicing is performed. |
| Molina, Aguirre and Gorla, ASE (2025), [State Field Coverage: A Metric for Oracle Quality](https://doi.org/10.1109/ASE63991.2025.00222) | The metric uses static information about object fields that an oracle may access. The authors compare it with mutation detection. | Our two projections expose a Boolean or the full result tuple. At the same three upper inputs, the number of detected output classes changes from 9 to 26. The denominator remains 29 in both cases. |

### When does the best triple cease to be unique?

For a complete output comparison, let each detection set contain the inputs where a changed function differs from the reference. [The weighting analysis](corpus/weights.py) scores all 166,650 triples under four choices of target. Each row has its own denominator.

| Unit receiving one vote | 49, 50, 51 | 1, 50, 51 | Number of best triples |
| --- | ---: | ---: | ---: |
| Source edit | 27 / 31 | 30 / 31 | 1 |
| Distinct output vector | 26 / 29 | 28 / 29 | 1 |
| Distinct detection set | 18 / 21 | 20 / 21 | 1 |
| Inclusion-minimal detection set | 2 / 4 | 3 / 4 | 4 |

The [recorded counts](corpus/weights.json) illustrate a difference between full adequacy and partial scores. The four minimal detection sets are the singletons at 0, 1, 50 and 51. Each other detection set contains at least one of them. Preserving just these four requirements leaves the **minimum complete suite** unchanged but assigns the same score to all four triples drawn from that suite. A uniqueness claim for the three-input optimum therefore needs the scoring rule as well as the fault model.

## Historical changes and the limits of mutation evidence

| Research | Evidence | Interpretation here |
| --- | --- | --- |
| Just et al., FSE (2014), [Are mutants a valid substitute for real faults in software testing?](https://doi.org/10.1145/2635868.2635929) | With 357 real faults in five applications, the authors report an association between mutant and real-fault detection after accounting for code coverage. | This supports asking whether synthetic results transfer. An association across their systems cannot calibrate the 29 local classes as field failure probabilities. |
| Papadakis et al., ICSE (2018), [Are mutation scores correlated with real fault detection? A large scale empirical study on the relationship between mutants and real faults](https://doi.org/10.1145/3180155.3180183) | On CoreBench and Defects4J, correlations were weak after controlling for suite size. Highly ranked suites could still improve over same-size random selection. | The two studies address different controls. We compare suites at the same input count and report historical edits separately. These data do not measure the correlation of mutation and defect scores on a shared population of programs. |
| Karampatsis and Sutton, MSR (2020), [How Often Do Single-Statement Bugs Occur? The ManySStuBs4J Dataset](https://doi.org/10.1145/3379597.3387491) | The dataset mines Java edits and classifies changes against recurring templates. | We filter operator replacements with unchanged operands. Evaluating abstract ordered relations at less-than, equal and greater-than values identifies semantic disagreements. Whether a Java program reaches the expression or propagates a disagreement to a user remains unknown. |
| Kamienski et al., MSR (2021), [PySStuBs: Characterizing Single-Statement Bugs in Popular Open-Source Python Projects](https://doi.org/10.1109/MSR52588.2021.00066) | The authors mine recurring single-statement change patterns in Python projects. [The pinned dataset version](https://doi.org/10.5281/zenodo.4466930) supplies the edit records. | [Function replay](field/replay.py) runs selected before-and-after code with controlled fixtures. [Observations](field/observations.json) record guard visits and output differences. A matching output on a fixture can reflect masking, reachability or insufficient fixture variation. |

Three forms of evidence remain distinct. The export study measures agreement with a specification. The Java analysis measures discrimination between two abstract relations. The Python executions measure differences in a controlled environment. A mined change need not be a confirmed defect, a corrected version need not implement every requirement, and a regression in an extracted function need not surface in the original application. Pooling these observations into a single accuracy figure would erase those distinctions.

## Search record

This targeted review was checked on 18 December 2026. Web searches combined “boundary value analysis optimal test case generation”, “automated black-box boundary value detection”, “quality diversity SETBVE”, “partition testing random testing”, “test suite reduction hitting set”, “minimal sets of mutants”, “equivalent mutants”, “oracle quality checked coverage”, “state field coverage”, “mutants real faults test suite size”, “ManySStuBs4J” and “PySStuBs”. Publisher records, conference pages, institutional repositories and author manuscripts supplied the comparisons. DOI metadata was checked against bibliographic records. SETBVE is cited by its online publication year.

Thirteen papers were selected for direct relevance to a design choice, comparison or threat to validity. The ISTQB document is methodological guidance and the Zenodo record identifies the dataset. Neither is counted as a separate peer-reviewed study. This is a targeted narrative comparison. It does not establish exhaustive coverage or priority.

## What a project build contributes

[Defects4J](https://doi.org/10.1145/2610384.2628055) supplies curated Java faults and test infrastructure. [BugSwarm](https://doi.org/10.1109/ICSE.2019.00048) preserves reproducible pairs involving build failures and fixes. Our [project replication](projects/) starts from prior syntactic selections and adds API probes, including cases in which the original tests remained green. This answers a different question from selecting pairs on the presence of a triggering test. A change in a project response still needs an independent specification to establish a fault. The native test failures, excluded sources, build substitutions and one project that could not compile are part of the evidence.
