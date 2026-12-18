# Do the same three test inputs travel across projects?

**Nine historical function pairs in eight Python projects took the same 101 input lengths.** Copying the export example's 49, 50 and 51 distinguished zero pairs. Moving the three probes to each parent's edited threshold distinguished eight. In the ninth pair, an earlier return prevented the altered guard from seeing the one distinguishing input. This comparison uses knowledge of the edited line, a material advantage over fixed probes.

[Source manifest](sources.json) · [Observed differences](observations.json) · [Per-case budgets and scores](results.json) · [Fixtures](fixtures.py) · [Analysis](analyze.py)

## Replication

Run these commands from the root of the portfolio repository with CPython 3.10 or later. The recorded replay used CPython 3.14.3. The first two commands require no network or third-party modules. They recompute all summaries from the recorded observations and check input sets, independent probability calculations, outcomes, unreachable branches and the equal-budget enumeration.

```sh
python3 -B labs/boundary/field/analyze.py --check
python3 -B -m unittest discover -s labs/boundary/field -v
```

For full execution, use a separate cache outside the site tree. The first call uses curl with TLS verification to download the 20 MB CSV and 24 versioned Python source files. The second call repeats the execution offline using the cache. Both commands compare the observation file byte for byte. No credentials are required.

```sh
python3 -B labs/boundary/field/replay.py ../boundary-cache --download
python3 -B labs/boundary/field/replay.py ../boundary-cache
```

The replay script checks each SHA-256 before parsing. It also verifies both Git blob identifiers against the dataset, the exact changed lines and the name of each function. It compiles only the reviewed function spans in the pinned manifest. It omits decorators and module initialization. For independent verification, inspect the spans and [adapters](fixtures.py) before running, especially if changing any source pin. The restricted globals provide fixtures and do not isolate untrusted code. To intentionally regenerate the observations use `replay.py ../boundary-cache --write`, inspect the changes, then run `analyze.py` without `--check`.

## Sampling frame and attribution

The source is [PySStuBs, Zenodo record 4466930](https://doi.org/10.5281/zenodo.4466930), published under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). [Kamienski, Palechor, Hindle and Bezemer, MSR 2021](https://softwareprocess.es/homepage/papers/2021-kamienski2021msr-pysstubs/) describe its mining procedure. This study filters the records and adds source pins, fixtures, paired executions and analyses. The repository distributes those derived materials. Original project source files are fetched from their maintainers and remain under their respective licenses. Each project's license file at the sampled revision is linked below.

The CSV SHA-256 is `9fd2311fc6c52741a21f03b3e9cdf453e3f0fed1864bd6c28ae7514bfa1124f5`. We numbered data rows starting at 1 after the header. In [replay.py](replay.py), the full-line pattern accepts a single `if` comparing the length of one simple variable to a decimal integer. Both versions must use the same variable, differ textually and have thresholds in 0…100. This restrictive choice aligns test coordinates with the original domain. It excludes compound predicates, expressions involving attributes, loops and spelling variants.

- Of 73,013 rows, 18 matched the syntax and range.
- Five rows involved key or password handling (29,502–29,505 and 59,576). These were excluded from this non-security study.
- Row 50,236 repeated the Salt hostname correction in a merge. We kept the first sampled occurrence, row 9,555.
- The 12 retained pairs span 11 repositories. All matched both upstream blobs. Three pairs require narrower input ranges. They remain in the extended results.

This is a retrospective sample selected after inspection. An upstream correction, a changed rule and a cleanup can all appear in the corpus. A behavioral difference establishes a difference under the fixture. Classifying every change as a user-visible bug would require independent specifications and stronger external evidence.

## What ran

Each case uses the whole enclosing Python function or method before and after a commit, executed with deterministic substitutes for external collaborators. We hold other inputs fixed and vary a single integer `n`. Each version receives fresh state. Each pair contributes one binary hit if at least one selected input distinguishes its versions. The observable includes return values, materialized generator output, expected exception class, or the indicated recorded side effect. Unexpected exceptions abort execution. The exception-bit comparator keeps only whether an exception was raised. The guard-alone comparator directly evaluates the edited relation on `n` and ignores reachability.

The primary comparison uses the nine pairs with an identical test domain of 0…100, which yields 909 paired inputs. They are syntactically exercisable function inputs. Some values, such as zero-length symbol paths, can be atypical or unreachable through an application's public interface. The remaining 105 paired inputs use smaller domains. Together we ran 1,014 paired inputs or 2,028 function calls. A paired input costs two calls.

| Row · upstream change | Input varied and observation | Changed n | License |
|---|---|---|---|
| [9555 · build_network_settings](https://github.com/saltstack/salt/commit/faf171f7674aea8559f8d73a7c376a2481920255) | Salt · hostname fields (1…2), Debian file destinations recorded in memory. A short hostname raised IndexError in the parent. | 1 | [Apache-2.0](https://github.com/saltstack/salt/blob/faf171f7674aea8559f8d73a7c376a2481920255/LICENSE) |
| [9652 · math_match_funcdef_handle](https://github.com/evhub/coconut/commit/e7754d5d3cecc7b718c5e7aea7e6af7d77e68226) | Coconut · tokens to shorthand matching, rendered text or exception class. | 1, 2 | [Apache-2.0](https://github.com/evhub/coconut/blob/e7754d5d3cecc7b718c5e7aea7e6af7d77e68226/LICENSE.txt) |
| [24133 · check_style_and_encoding](https://github.com/sphinx-doc/sphinx/commit/a1a80ab509fbf01aa459e0ec5a5c9b66f011ee47) | Sphinx · repeated ASCII bytes on one line, style warnings. This is a policy change. | 91, 92, 93, 94, 95 | [BSD-2-Clause](https://github.com/sphinx-doc/sphinx/blob/a1a80ab509fbf01aa459e0ec5a5c9b66f011ee47/LICENSE) |
| [30754 · verify_var](https://github.com/python/mypy/commit/ea3f83fa866d59d76400df502bdfbff8182cfdbc) | mypy · object path components for a missing variable, materialized diagnostic records. | 2 | [MIT](https://github.com/python/mypy/blob/ea3f83fa866d59d76400df502bdfbff8182cfdbc/LICENSE) |
| [38782 · get_value](https://github.com/encode/django-rest-framework/commit/0078f661048fba5f71a44ee2d10334197f1181b7) | Django REST framework · repeated plain form values without indexed keys, returned list. | 1 | [BSD-2-Clause](https://github.com/encode/django-rest-framework/blob/0078f661048fba5f71a44ee2d10334197f1181b7/LICENSE.md) |
| [39931 · asDict_async](https://github.com/buildbot/buildbot/commit/f1f61e3021f4bbb789433dd3173c04ba12c80897) | Buildbot · selected codebases for one unrelated pending request, final pending count. A synchronous driver supplies deferred results. | 1 | [GPL-2.0-only](https://github.com/buildbot/buildbot/blob/f1f61e3021f4bbb789433dd3173c04ba12c80897/master/COPYING) |
| [41949 · add_paren_proc](https://github.com/evhub/coconut/commit/f8885421d3473a134f9b6d6acfe764c58a7bded3) | Coconut · parentheses tokens, rendered text or exception class. | 0, 1 | [Apache-2.0](https://github.com/evhub/coconut/blob/f8885421d3473a134f9b6d6acfe764c58a7bded3/LICENSE.txt) |
| [45135 · work](https://github.com/PokemonGoF/PokemonGo-Bot/commit/434cb3a38da9675d304f5b916b1a235be6cb7ed4) | Pokémon Go Bot · synthetic group size, requests counted in memory. No external actions. | 1 | [MIT](https://github.com/PokemonGoF/PokemonGo-Bot/blob/434cb3a38da9675d304f5b916b1a235be6cb7ed4/LICENSE) |
| [49187 · check_attachment_reference_change](https://github.com/zulip/zulip/commit/1a70fac883c2c8cb683a74a0aba0497faaad5add) | Zulip · distinct newly added references, claim requests counted against a fake empty removal query. | 1 | [Apache-2.0](https://github.com/zulip/zulip/blob/1a70fac883c2c8cb683a74a0aba0497faaad5add/LICENSE) |
| [62096 · _concretize](https://github.com/angr/angr/commit/f18f5a4c2722bab58212ae8408a5acbc36385695) | angr · returned list size from a stub limited to two values (0…2), list versus None. | 0, 1 | [BSD-2-Clause](https://github.com/angr/angr/blob/f18f5a4c2722bab58212ae8408a5acbc36385695/LICENSE) |
| [62166 · generateBounce](https://github.com/twisted/twisted/commit/3788c6d841b39e3ec5b7e2063c7eacc834b7fe67) | Twisted · first line length including newline (1…100), zero-offset in-memory text over 10,000 characters, deterministic header and returned body. | None | [MIT](https://github.com/twisted/twisted/blob/3788c6d841b39e3ec5b7e2063c7eacc834b7fe67/LICENSE) |
| [64687 · conf_file](https://github.com/readthedocs/readthedocs.org/commit/534ef08aee4b1cc0a65f6d70501507f05ef7564a) | Read the Docs · candidate paths with no doc preference, chosen path or configuration exception class. | None | [MIT](https://github.com/readthedocs/readthedocs.org/blob/534ef08aee4b1cc0a65f6d70501507f05ef7564a/LICENSE) |

Two examples tie a fixture to an upstream report. The [DRF change for issue 3235](https://github.com/encode/django-rest-framework/commit/0078f661048fba5f71a44ee2d10334197f1181b7) describes the single-value case. The extracted function returned an empty list before and a singleton afterward. The [Zulip change](https://github.com/zulip/zulip/commit/1a70fac883c2c8cb683a74a0aba0497faaad5add) also corrected a test fixture for the third attachment. With one added reference our spy saw zero claim requests before and one afterward. These are independent fixture runs. The original projects' test suites and production services were not run.

**Two negative cases.** For Read the Docs, one candidate path is returned before the edited comparison. The line trace excludes 1 from both versions' visit sets. In Twisted, the same patch also changed two seek operations. At initial offset zero the parent uses the short-message path regardless of the actual size. The edited comparison was never reached in the parent. The later function used the large-message path and preserved the same content. Both pairs remain in the denominators. Looking only at the changed predicate predicts a difference at 1 for each.

## Probe selection

- **Fixed** suites apply the numbers from the export model unchanged. They test numerical transfer across different tasks. They do not reproduce a domain expert's choice of boundaries for the new project.
- **Parent literal** uses the integer in the edited line before the change. Its neighbors policy takes that integer and both immediate neighbors, clamps each to the function's domain and removes duplicates. Its window policy shifts the window inward to preserve three distinct inputs where possible.
- **Later literal** uses the same rules with the revised integer. It has future information and serves as a retrospective reference.
- Both local policies assume the changed statement is known. The parent policy avoids reading the later integer when generating inputs, but still benefits from fault localization. These are literal-centered policies. For a strict comparison, the literal and the last accepted value may differ.

In narrow domains, fixed suites omit out-of-range inputs. The output retains a zero budget when no point is available. The primary comparison avoids that issue by using only the common domain.

## Results on the common domain

Counts are out of nine historical function pairs. The **observed** column compares the stated behavior. The **exception** column observes one bit. The **predicate** column assumes the edited check is reachable in both versions. Total cost counts distinct paired inputs summed over the nine cases.

| Strategy | Cost | Observed | Exception | Predicate | Expected observed under uniform input |
|---|---:|---:|---:|---:|---:|
| 49, 50, 51 | 27 | 0 | 0 | 0 | 0.409 |
| 1, 50, 51 | 27 | 6 | 2 | 7 | 0.409 |
| 0, 1, 50, 51 | 36 | 6 | 2 | 7 | 0.540 |
| 0, 1, 2, 49, 50, 51 | 54 | 7 | 2 | 8 | 0.797 |
| Parent literal | 9 | 6 | 1 | 6 | 0.139 |
| Parent neighbors | 25 | 8 | 2 | 9 | 0.389 |
| Parent window | 27 | 8 | 2 | 9 | 0.409 |
| Later literal | 9 | 4 | 2 | 5 | 0.139 |
| Later neighbors | 23 | 8 | 2 | 9 | 0.369 |
| Later window | 27 | 8 | 2 | 9 | 0.409 |

The four-point set that suffices for the synthetic operator family missed the Sphinx change at lengths 91…95 and the mypy change at 2. The remaining Read the Docs pair had no distinguishing input in this fixture. The additional input 0 exposed no new pair beyond 1, 50, 51. Exception-only observation hid six of the eight behaviorally distinguishable pairs.

For each pair let N be the number of inputs, h the number exposing a difference, and k the strategy's actual cost for that pair. A uniform k-subset without replacement hits the pair with probability `1 − C(N − h,k)/C(N,k)`. Summing those probabilities yields the last column. Uniform sampling is an explicit null model. It makes no assumption about how often users submit particular lengths.

**All shared triples.** We also scored all 166,650 three-element subsets, applying one shared subset across the nine pairs. Of these, 129,766 distinguished zero pairs and only five distinguished all eight observable changes. Those five use 1, 2 and one of 91…95. This is an in-sample optimum. The histogram in [results.json](results.json) is checked against the independent probability formula.

**Project weighting.** Both Coconut changes come from one repository. Weighting projects equally after averaging within each project gives 62.5% for 1, 50, 51 and 87.5% for the parent window. Dropping each project in turn gives ranges of 57.1–71.4% and 85.7–100% respectively. These ranges measure sensitivity to composition. With eight projects sampled by syntax, they cannot estimate population uncertainty.

**Restricted-domain extension.** Across all 12 pairs the parent neighbors policy distinguished 10 at a cost of 30 paired probes. The later neighbors policy distinguished 10 at a cost of 29. Only three of those ten produced a change in the exception bit. A direct comparison of the threshold predicates alone predicts 12 hits. The per-case data report exact probe sets and budgets, separately from aggregate totals.

## Interpretation and limits

Selecting literal changes in length checks strongly favors tests near the prior literal. Several edits involve the same single-element error. The sample can reveal failures of transferring fixed numerical inputs and losses from weak assertions. It cannot rank general-purpose test generators, estimate prevalence, demonstrate statistical superiority across populations or establish performance on unseen systems.

One fixture per pair leaves other execution paths untested. The protocol substitutes external state and runs historical bodies on modern CPython with deferred annotations. It compares available revisions, including any co-changes inside each function. It does not isolate causality to a single edit. The source manifest pins both commits and file hashes. The [observation file](observations.json) preserves all differing responses, guard visit sets and hashes over each ordered response vector including equal outputs. The [analysis script](analyze.py) uses those records to distinguish equality at the predicate, exception and fixture-response levels.
