# Do isolated length differences survive project execution?

Two projects reproduced the isolated response vectors across all 101 lengths and both revisions. A third project, Twisted, reproduced a negative result at the original file offset. Changing that offset exposed a co-change in the same function. These are three purposively selected follow-ups from the [twelve-pair function study](../../field/README.md). They add no independent projects to that sample.

We downloaded the full repository archives for six revisions. We ran **the complete unit-test entry points for Django REST framework and Sphinx** in one fixed environment each. For Twisted we ran **only its bounce test module**. The complete runs contain failures. They cover neither every historical CI dependency combination nor separate lint and documentation jobs.

[Versions and SHA-256 locks](sources.json) · [Test summaries and probe vectors](results.json) · [Runner](replay.py) · [Probes](probe.py) · [Offline checks](check.py)

## Native test outcomes

| Project and PySStuBs row | Revision | Runner count | Passed | Failed | Skip events | Exit |
|---|---|---:|---:|---:|---:|---:|
| Django REST framework 38782 | [Parent](https://github.com/encode/django-rest-framework/tree/08d60f5cc2ca1be2c58bca159853a0ee84f8b058) | 733 | 730 | 3 | 0 | 1 |
| Django REST framework 38782 | [Change](https://github.com/encode/django-rest-framework/commit/0078f661048fba5f71a44ee2d10334197f1181b7) | 733 | 731 | 2 | 0 | 1 |
| Sphinx 24133 | [Parent](https://github.com/sphinx-doc/sphinx/tree/4660d9b3bea5c822b871f8726b38a94420e7d0ae) | 591 | 575 | 1 | 16 | 1 |
| Sphinx 24133 | [Change](https://github.com/sphinx-doc/sphinx/commit/a1a80ab509fbf01aa459e0ec5a5c9b66f011ee47) | 591 | 575 | 1 | 16 | 1 |
| Twisted 62166, bounce module | [Parent](https://github.com/twisted/twisted/tree/50c200c6ba3e36e20db404e5df1275d07f8bddf1) | 3 | 3 | 0 | 0 | 0 |
| Twisted 62166, bounce module | [Change](https://github.com/twisted/twisted/commit/3788c6d841b39e3ec5b7e2063c7eacc834b7fe67) | 3 | 3 | 0 | 0 | 0 |

No run reported a test error. The Sphinx counts use the verbose nose output. Its 591 started tests comprise 575 successes, one failure and 15 test skips. One additional module setup skip brings the skip-event count to 16. The skips relate to SQLAlchemy (10), Xapian (1), LaTeX (2), Texinfo (1) and gettext tooling (2, including [internationalization module setup](https://github.com/sphinx-doc/sphinx/blob/a1a80ab509fbf01aa459e0ec5a5c9b66f011ee47/tests/test_intl.py#L43-L61)). No test names were filtered from either full run.

### Django REST framework

We invoked `python -B runtests.py --fast -q -ra --disable-warnings`. The [upstream driver](https://github.com/encode/django-rest-framework/blob/0078f661048fba5f71a44ee2d10334197f1181b7/runtests.py) sends the complete tests directory to pytest. The fast option disables separate style checks.

- [TestHTMLInput.test_querydict_list_input_only_one_input](https://github.com/encode/django-rest-framework/blob/0078f661048fba5f71a44ee2d10334197f1181b7/tests/test_fields.py) failed in the parent and passed after the change. Both versions include the same test. It expects one submitted integer to survive deserialization. The parent returned an empty list.
- [TestViewNamesAndDescriptions.test_markdown](https://github.com/encode/django-rest-framework/blob/0078f661048fba5f71a44ee2d10334197f1181b7/tests/test_description.py#L134) failed twice. Markdown 2.6.2 called the removed ElementTree method `getiterator`.
- [TestUserSetter.test_calling_user_fails_when_attribute_error_is_raised](https://github.com/encode/django-rest-framework/blob/0078f661048fba5f71a44ee2d10334197f1181b7/tests/test_request.py#L259-L269) failed twice. Python 3.9 included the module name in the AttributeError message and the historical test expected different wording.

For a separate probe, we used the project's test settings and a real Django QueryDict with zero through 100 repetitions of `x=a`. A serializer with a ListField had to validate and return exactly the result of the bound field. The only changed response was at one entry, from `[]` to `["a"]`.

**Compatibility.** No DRF files were patched. The isolated environment uses Django 1.8.19, pytest 6.2.5, pytest-django 3.10.0, django-guardian 1.4.9, django-filter 0.10.0 and Markdown 2.6.2. These pins differ from parts of the original [tox matrix](https://github.com/encode/django-rest-framework/blob/0078f661048fba5f71a44ee2d10334197f1181b7/tox.ini). In Django's ModelBase only, the runner forwards an existing `__classcell__` to type construction so the model classes load on Python 3.9. Both revisions use this same environment.

### Sphinx

We ran `python -B tests/run.py -v` using the [upstream nose driver](https://github.com/sphinx-doc/sphinx/blob/a1a80ab509fbf01aa459e0ec5a5c9b66f011ee47/tests/run.py). The only failure on each side was [SkipMemberTest.test_namedtuple](https://github.com/sphinx-doc/sphinx/blob/a1a80ab509fbf01aa459e0ec5a5c9b66f011ee47/tests/test_ext_napoleon.py#L134-L144). Napoleon retained the default skip decision for the named-tuple method `_asdict` where the test expected inclusion.

We separately invoked the [complete source-style checker](https://github.com/sphinx-doc/sphinx/blob/a1a80ab509fbf01aa459e0ec5a5c9b66f011ee47/utils/check_sources.py) as a subprocess on a directory of 101 Python files. File n contains n ASCII letters without a newline. Zero denotes an empty file. We parsed its file-specific diagnostics and checked the error count, exit status and stderr. The parent warned on lengths 91–100 and the later version on 96–100. Only 91–95 changed. This was a change in line-length policy. It does not measure defects in the documentation builder.

**Compatibility.** During test collection a temporary sitecustomize module supplies the removed `html.parser.HTMLParseError` name needed by linkcheck. The parser is unchanged. For the Python 2 checker CLI alone, a temporary copy imports io under the cStringIO name and uses a bytes literal for the name_mail_re pattern interpolated into a bytes regex. The checker’s length predicate, parsing loop and output logic remain unchanged. The two exact substitutions are in [probe.py](probe.py). The repository snapshots remain unpatched.

### Twisted sensitivity check

We imported the historical package directly from its src directory without changes and ran `python -B -m unittest -v twisted.mail.test.test_bounce`. These [three upstream tests](https://github.com/twisted/twisted/blob/3788c6d841b39e3ec5b7e2063c7eacc834b7fe67/src/twisted/mail/test/test_bounce.py) concern message formatting. We did not run the full Twisted suite.

The separate probe passes a StringIO stream to the real generateBounce. For n from 1 to 100 the first line contains n − 1 letters and a newline. The remaining text contains 10,001 letters. We verified both envelope addresses and hashed every returned body after the final-recipient header. Generated metadata such as message identifiers and timestamps is excluded.

| Initial stream offset | Parent body begins at | Later body begins at | Changed bodies |
|---|---:|---:|---:|
| 0, original fixture | 0 | 0 | 0 / 100 |
| 1, exploratory control | 2 | 1 | 100 / 100 |

Indices start at zero. The parent uses a seek operation that places the stream at position two when measuring its size. Its subsequent seek interprets the initial offset as a mode. The later revision measures from the end and restores the absolute offset. The [same commit](https://github.com/twisted/twisted/commit/3788c6d841b39e3ec5b7e2063c7eacc834b7fe67) changed both seek operations and the length comparison. This post hoc control shows that the original negative result depends on fixture state. The observed differences cannot be attributed to the comparison alone.

## Reproduction

Run from the portfolio repository root. The fast standard-library check runs with Python 3.9 or newer and reads only committed evidence.

```sh
python3 -B labs/boundary/projects/python/check.py
```

The check reconstructs all expected outputs, verifies all four DRF and Sphinx output-vector hashes against the [isolated observations](../../field/observations.json), and compares each Twisted body hash to its expected slice. It also reconstructs the original Twisted fixture's header-normalized output hash. The complete project headers have variable fields, so this comparison is limited to the envelope and body. The check validates failure identities, skip accounting and the revision links. Running the check alone does not execute any upstream code.

The recorded execution used CPython 3.9.6 on macOS arm64, the built-in venv bootstrap with pip 21.2.4, curl and sandbox-exec. Use a new cache directory outside the repository. The first command downloads the six hash-pinned source archives and wheel files. The second repeats the execution without downloading anything.

```sh
/usr/bin/python3 -B labs/boundary/projects/python/replay.py ../python-project-cache --download
/usr/bin/python3 -B labs/boundary/projects/python/replay.py ../python-project-cache
```

[replay.py](replay.py) verifies SHA-256 for every archive, checks the edited file against the [original source pins](../../field/sources.json), and uses a new virtual environment per project and a new extracted tree per revision. Wheel installation uses no index or dependency resolution. Only the pinned wheels and interpreter bootstrap packages are used. Test and probe processes have a reduced environment, fixed hash seed, dedicated temporary paths, network access denied and file writes restricted on macOS. No production servers or credentials are used. As with any historical code, use a disposable environment.

The cache retains six native test logs and a deterministic replay-results.json. Source trees and virtual environments are temporary. A successful verification means the recorded outcomes, **including upstream failures**, were reproduced. A changed runner summary, test identity or probe vector fails verification. A changed archive fails its digest check even if the commit name matches. The `--write` option replaces the tracked results and is reserved for intentional regeneration.

An alternative Linux x86-64 wheel selection is pinned for MarkupSafe and zope.interface. This path is unverified. To try it, prepare the cache with `--download --fetch-only` on Linux and run the second command with `--isolated-linux` inside a disposable, already network-disabled Linux container with CPython 3.9. That flag does not establish isolation. Platform tools can change skip counts.

Upstream source and wheel contents remain with their publishers. The [function study](../../field/README.md) credits PySStuBs and links original project licenses. This directory stores the harness, source locks and compact outcomes only.
