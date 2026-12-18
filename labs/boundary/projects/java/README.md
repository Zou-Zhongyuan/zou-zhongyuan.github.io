# From mined comparisons to full Java builds

A comparison can change an API result while every test selected by the project's normal build still passes. In Jackson Databind, looking up parameter annotations one position past the last valid index changed from an exception to `null`. Both revisions passed 1,239 native test executions. GCViewer and Joda-Time provide contrasting cases where the existing suite also exposed a difference.

[Source and tool pins](pins.json) · [Maven artifact checksums](central.sha256) · [Test counts, failure messages, probe outputs and breakpoint hits](observations.json) · [Runner](replay.py) · [Offline checks](verify.py)

## Scope and selection

We inspected the [1,104 transfer sites](../../corpus/edits.json) for compact historical Java projects with identifiable build targets and accessible public APIs. Four project pairs reached build attempts. This was a purposive, post hoc selection. The identifiers below are zero-based indices in the larger ManySStuBs4J file. The [corpus parser](../../corpus/java.py) records the snapshot hash and inclusion rules. These projects are **already in the transfer sample**. They provide an execution check on specific examples. They add no projects to the transfer denominator.

We obtained complete repository archives at the recorded parent and changed commit, checked the parent relationships against the upstream commit metadata, and compared the trees before building. Each of the first two pairs changes only one line in one file. Joda-Time changes four conditions in one source file and adds release notes. Its four sites form one joint intervention. All builds used fresh directories, each project's own test configuration and unchanged Java sources and tests. The only dependency substitution is documented below.

| Project and upstream change | Site | Production and test sources compiled per revision | Native test executions per revision | Failures, parent → change | Errors / skipped on either side |
| --- | --- | ---: | ---: | ---: | ---: |
| [GCViewer](https://github.com/chewiebug/GCViewer/commit/2e76a63b21e982ae2b0b19b96439a627ca430c29) | 34573 | 79 + 25 | 57 | 1 → 0 | 0 / 0 |
| [Jackson Databind](https://github.com/FasterXML/jackson-databind/commit/f062a1447d41c3662bbc72986368563b6d305b30) | 1778 | 373 + 280 | 1,239 | 0 → 0 | 0 / 0 |
| [Joda-Time](https://github.com/JodaOrg/joda-time/commit/31ea144fd1fc493c2f2717d61b279c6caddae4db) | 6471–6474 | 166 + 157 | 4,157 | 21 → 0 | 0 / 0 |
| [Apache Commons Lang](https://github.com/apache/commons-lang/commit/a453bf410b8ebf12ad8c009115e3e7dd94995e73) | 27607 | Compilation failed twice | No tests ran | Unavailable | Unavailable |

**Counting rule.** Maven ran the complete configured `test` phase with no user test selector or skip flag. GCViewer selects `TestAll` and Joda-Time selects `TestAllPackages`. Jackson's own [POM](https://github.com/FasterXML/jackson-databind/blob/f062a1447d41c3662bbc72986368563b6d305b30/pom.xml#L111-L118) excludes `com/fasterxml/jackson/failing/*.java`, matching 20 source files. Those exclusions precede Surefire's skipped count. There were 237 Jackson report files per revision. Joda-Time ran 4,156 distinct class and method identifiers, with `org.joda.time.chrono.gj.MainTest#testChronology` listed twice. The complete sorted multiset of identifiers has the same SHA-256 on both sides of each pair. The two parent builds with test failures correctly returned exit code 1. Their compiled classes were available to probe.

**Compatibility and failure record.** The pinned Jackson POM requests `jackson-core:2.4.4-SNAPSHOT`. Both original builds failed dependency resolution. We substituted the published `jackson-core:2.4.4` in that one dependency on both sides. The application version, annotations library, test selection and production sources are unchanged. Interpretation is conditional on that substitution. Commons Lang's Ant build targets Java 1.1. We supplied source level 1.3 for the legacy `enum` package, the JDK compiler tools and JUnit 3.7. Both revisions fail at a three-argument call to `DurationFormatUtils.format(long,String,boolean)` with no matching overload. The runner reproduces this failure and leaves the code unpatched.

## Independent API probes

Each point runs in a fresh JVM against the project's compiled classes. A second invocation uses the [Java Debug Interface](Trace.java) to stop at the edited lines, with matching standard output required. The log records line numbers reached in all 18 project, revision and input combinations. The trace establishes control reaching the source location. It does not identify the effect of an individual subexpression in isolation. The native suites run separately, without breakpoints.

### GCViewer

[GCViewerProbe.java](GCViewerProbe.java) adds three collection events to a fresh model at times 1, 3 and 3 + δ. The first interval gives a nonzero reference sum. Line 324 in [GCModel](https://github.com/chewiebug/GCViewer/blob/2e76a63b21e982ae2b0b19b96439a627ca430c29/src/main/java/com/tagtraum/perf/gcviewer/GCModel.java#L324) changes from `> 0` to `>= 0`. We require the second visit to that line so the prefix alone cannot satisfy the check.

| δ | Parent count / sum / mean | Changed count / sum / mean |
| ---: | --- | --- |
| −1 | 1 / 2 / 2 | 1 / 2 / 2 |
| 0 | 1 / 2 / 2 | 2 / 2 / 1 |
| +1 | 2 / 3 / 1.5 | 2 / 3 / 1.5 |

The zero interval alters the mean while leaving the sum unchanged. A sum-only oracle misses it. The upstream `testG1GcVerbose` independently checked a log fixture's average interval. The parent returned 0.040275201612903225 against an expected 0.04026167.

### Jackson Databind

[JacksonProbe.java](JacksonProbe.java) wraps a real two-argument constructor with two annotation maps and calls `getParameterAnnotations`. The breakpoint at [line 110](https://github.com/FasterXML/jackson-databind/blob/f062a1447d41c3662bbc72986368563b6d305b30/src/main/java/com/fasterxml/jackson/databind/introspect/AnnotatedWithParams.java#L110) was reached for each index. The upper check changes from `<= length` to `< length`. Index 1 returns the second map by identity on both revisions. Index 2 raises `ArrayIndexOutOfBoundsException` in the parent and returns `null` after the change. Index 3 returns `null` on both. This probe finds a public method difference. It does not show that a normal deserialization request supplies index 2.

### Joda-Time

[JodaProbe.java](JodaProbe.java) calls both public short-name overloads for New York with the English locale. In [DefaultNameProvider](https://github.com/JodaOrg/joda-time/blob/31ea144fd1fc493c2f2717d61b279c6caddae4db/src/main/java/org/joda/time/tz/DefaultNameProvider.java#L73), four checks change from `length == 5` to `length >= 5`. Both lookups reached the corresponding English and local searches, at lines 73 and 81 for the three-argument overload and 135 and 143 for the four-argument overload. The trace observed all four lines on each revision for each table.

| Zone row width | Data supplied | Parent, both overloads | Change, both overloads |
| ---: | --- | --- | --- |
| 5 | Single legal row via [service provider](ZoneFixture.java) | EST | EST |
| 6 | Same row with an extra name via service provider | null | EST |
| 7 | JDK English table, 589 rows of this width | null | EST |

The service provider uses `DateFormatSymbols.setZoneStrings` in separate Java 8 processes. It is absent from the native test runs and the width-7 control. Widths 5 and 6 exercise equality and above through the actual library. We did not supply an unsupported four-column zone row. The 21 native failures include timezone names rendered as numeric offsets. The joint patch and runtime locale data limit attribution to any single site.

## Reproduce

From the site repository root, use Python 3.12 or newer. This fast check needs no Java installation, external packages or network. It checks the lock, joins the sites to the transfer records, compares the native counts and checks expected responses and breakpoint sets. It cannot re-establish execution from a summary alone.

```sh
python3 -B labs/boundary/projects/java/verify.py
# Equivalent entry point
python3 -B labs/boundary/projects/java/replay.py --check
```

Full execution requires curl with `--retry-all-errors`, a writable external cache, and local JVM debugger connections. The recorded platform was Apple silicon macOS with Azul Zulu 8u514, Maven 3.9.9, Ant 1.10.15, UTF-8, UTC and an English US locale. A Linux x86-64 build of the same JDK is also pinned but untested. Locale tables, test environments and archive availability may vary.

```sh
python3 -B labs/boundary/projects/java/replay.py --replay ../java-cache --download
python3 -B labs/boundary/projects/java/replay.py --replay ../java-cache
```

The first command verifies SHA-256 for eight commit archives, the edited source files, tools and 595 Maven Central files (209 JARs and 386 POMs). The second reuses those downloads. Both extract fresh trees, copy only locked entries into a fresh local Maven repository, run Maven offline and compare normalized observations byte for byte. Each run retains full logs, XML reports, compiled classes and its candidate JSON under a new cache subdirectory. Use `--record` only to deliberately replace the tracked summary after inspection. Build home, temporary paths and environment variables are scoped to the run. Historical builds and tests execute third-party code with the current user's permissions. Use a disposable environment for independent runs.

## Interpretation

These examples connect three different facts that the large truth-table analysis cannot separate by itself. An input can reach an edited line, the public response can differ, and an existing test can check the difference. The probes use the change location and were designed after inspection. The six executed sites include four dependent edits. Neither the suite totals nor these selected probe outcomes estimate a detection rate for the 1,104 sites, the 168 projects or deployed applications.
