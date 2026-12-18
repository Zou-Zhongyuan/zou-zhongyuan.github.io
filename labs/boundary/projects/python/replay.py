"""Run complete historical Python unit suites and compare four full output vectors."""
import argparse
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
import json
from pathlib import Path
import platform
import re
import subprocess
import sys
import tarfile
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
FIELD = HERE.parents[1] / "field"
LOCK = json.loads((HERE / "sources.json").read_bytes())
PINS = {str(r["record"]): r for r in json.loads((FIELD / "sources.json").read_bytes())}
COMMANDS = {"38782": ["runtests.py", "--fast", "-q", "-ra", "--disable-warnings"],
            "24133": ["tests/run.py", "-v"],
            "62166": ["-m", "unittest", "-v", "twisted.mail.test.test_bounce"]}
SIDES = ("before", "after")


def digest(outputs):
    encoded = json.dumps([{"return": value} for value in outputs],
                         sort_keys=True, separators=(",", ":")).encode()
    return sha256(encoded).hexdigest()


def artifacts(cache, record):
    row = LOCK[record]
    for side, archive in row["archives"].items():
        yield cache / (record + "-" + side + ".tar.gz"), archive
    for wheel in row["wheels"]:
        if sys.platform == "linux":
            wheel = wheel.get("linux_x86_64", wheel)
        yield cache / wheel["url"].split("/")[-1], wheel


def fetch(item, download):
    path, spec = item
    if not path.exists() and download:
        content = subprocess.check_output([
            "curl", "-q", "-fsSL", "--proto", "=https", "--retry", "3",
            "--max-time", "120", spec["url"]])
        if sha256(content).hexdigest() != spec["sha256"]:
            raise RuntimeError("Download hash mismatch for " + path.name)
        path.write_bytes(content)
    if not path.is_file() or sha256(path.read_bytes()).hexdigest() != spec["sha256"]:
        raise RuntimeError("Missing or corrupt archive " + path.name)


def unpack(cache, record, side, workspace):
    archive = cache / (record + "-" + side + ".tar.gz")
    pin = PINS[record]
    url = "https://codeload.github.com/{}/tar.gz/{}".format(pin["project"], pin[side]["commit"])
    if LOCK[record]["archives"][side]["url"] != url:
        raise RuntimeError("Commit mismatch")
    tree = workspace / side
    tree.mkdir()
    with tarfile.open(archive) as tar:
        for member in tar:
            path = Path(member.name)
            if (path.is_absolute() or ".." in path.parts or
                    not (member.isfile() or member.isdir())):
                raise RuntimeError("Unexpected archive member")
        tar.extractall(tree)
    root, = tree.iterdir()
    if sha256((root / pin["path"]).read_bytes()).hexdigest() != pin[side]["sha256"]:
        raise RuntimeError("Edited module differs from the function study")
    return root


def prepare(record, cache, workspace):
    py = workspace / "venv/bin/python"
    temp = workspace / "tmp"
    temp.mkdir()
    env = dict(PATH="/usr/bin:/bin", HOME=str(workspace), TMPDIR=str(temp),
               PYTHONHASHSEED="1", PYTHONDONTWRITEBYTECODE="1", LANG="en_US.UTF-8",
               LC_ALL="en_US.UTF-8" if sys.platform == "darwin" else "C.UTF-8")
    wheels = [str(p) for p, _ in artifacts(cache, record) if p.suffix == ".whl"]
    subprocess.run([sys.executable, "-B", "-m", "venv", "venv"], check=True,
                   cwd=workspace, env=env)
    subprocess.run([py, "-B", "-m", "pip", "--isolated", "install", "-q", "--no-index",
                    "--no-deps", "--no-cache-dir", "--no-compile", *wheels],
                   check=True, cwd=workspace, env=env)
    if record == "38782":
        base = workspace / "venv/lib/python3.9/site-packages/django/db/models/base.py"
        text = base.read_text()
        old = "new_class = super_new(cls, name, bases, {'__module__': module})"
        new = ("new_class = super_new(cls, name, bases, {'__module__': module, "
               "**({'__classcell__': attrs.pop('__classcell__')} if '__classcell__' in attrs else {})})")
        if text.count(old) != 1:
            raise RuntimeError("Unknown Django model metaclass")
        base.write_text(text.replace(old, new))
    elif record == "24133":
        # Linkcheck imports a removed exception type. No parser call is replaced.
        compat = workspace / "compat"
        compat.mkdir()
        (compat / "sitecustomize.py").write_text(
            "import html.parser\nclass HTMLParseError(Exception):\n    pass\n"
            "html.parser.HTMLParseError = HTMLParseError\n")
        env["PYTHONPATH"] = str(compat)
    prefix = []
    if sys.platform == "darwin":
        root = json.dumps(str(workspace))
        policy = (
            '(version 1)(allow default)(deny network*)(deny file-write*)'
            '(deny file-read-data (subpath "/Users"))'
            '(allow file-read-data file-read-metadata file-write* (subpath ' + root + '))'
            '(allow file-write* (literal "/dev/null"))')
        prefix = ["/usr/bin/sandbox-exec", "-p", policy]
    return [*prefix, str(py), "-B"], env


def summary(record, text, status):
    if record == "62166":
        ran, = re.findall(r"^Ran (\d+) tests in ", text, re.M)
        if status or not text.rstrip().endswith("OK"):
            raise RuntimeError("Unexpected Twisted module result")
        return dict(ran=int(ran), passed=int(ran), skips=0, exit_code=status, failed=[], errors=0)
    if record == "38782":
        matches = re.findall(r"^(\d+) failed, (\d+) passed, \d+ warnings? in ", text, re.M)
        (failed, passed), = matches
        names = sorted(re.findall(r"^FAILED (tests/\S+)", text, re.M))
        result = dict(ran=int(failed) + int(passed), passed=int(passed), skips=0)
    else:
        ran, = re.findall(r"^Ran (\d+) tests in ", text, re.M)
        (skips, failed), = re.findall(r"^FAILED \(SKIP=(\d+), failures=(\d+)\)$", text, re.M)
        names = sorted(re.findall(r"^FAIL: (.+)$", text, re.M))
        ok = len(re.findall(r" \.\.\. ok$", text, re.M))
        setup_skips = len(re.findall(r"^SKIP$", text, re.M))
        if int(ran) != ok + int(failed) + int(skips) - setup_skips:
            raise RuntimeError("Unexpected nose denominator")
        result = dict(ran=int(ran), passed=ok, skips=int(skips), setup_skips=setup_skips)
    if status != 1 or len(names) != int(failed):
        raise RuntimeError("Unexpected upstream exit or failure count")
    return dict(**result, exit_code=status, failed=names, errors=0)


def run(cache, record):
    scope = "bounce module only" if record == "62166" else "full suite"
    report = {"command": COMMANDS[record], "scope": scope}
    with TemporaryDirectory(dir=cache) as folder:
        workspace = Path(folder)
        prefix, env = prepare(record, cache, workspace)
        for side in SIDES:
            root = unpack(cache, record, side, workspace)
            log = cache / (record + "-" + side + ".log")
            if record == "62166":
                env["PYTHONPATH"] = str(root / "src")
            print(scope, record, side, flush=True)
            with log.open("wb") as output:
                proc = subprocess.run(prefix + COMMANDS[record], cwd=root, env=env,
                                      stdout=output, stderr=subprocess.STDOUT, timeout=300)
            suite = summary(record, log.read_text(errors="replace"), proc.returncode)
            probe = [*prefix, "-c", (HERE / "probe.py").read_text(), record]
            outputs = json.loads(subprocess.check_output(probe, cwd=root, env=env, timeout=60))
            report[side] = {"suite": suite, "outputs": outputs}
            if record != "62166":
                report[side]["outputs_sha256"] = digest(outputs)
    return report


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("cache", type=Path)
    cli.add_argument("--download", action="store_true", help="fetch missing pinned archives")
    cli.add_argument("--fetch-only", action="store_true", help="only populate and verify cache")
    cli.add_argument("--isolated-linux", action="store_true", help="already in a disposable offline container")
    cli.add_argument("--write", action="store_true", help="regenerate the tracked results")
    args = cli.parse_args()
    cache = args.cache.resolve()
    cache.mkdir(parents=True, exist_ok=True)
    items = {path: spec for record in LOCK for path, spec in artifacts(cache, record)}
    with ThreadPoolExecutor(4) as pool:
        list(pool.map(lambda item: fetch(item, args.download), items.items()))
    if args.fetch_only:
        return
    if sys.version_info[:2] != (3, 9):
        cli.error("Use CPython 3.9 to execute the historical projects")
    if sys.platform != "darwin" and not (
            args.isolated_linux and sys.platform == "linux" and platform.machine() == "x86_64"):
        cli.error("Use macOS or specify --isolated-linux inside an offline x86_64 container")
    data = {record: run(cache, record) for record in sorted(LOCK)}
    result = HERE / "results.json"
    local = cache / "replay-results.json"
    local.write_text(json.dumps(data, sort_keys=True, separators=(",", ":")) + "\n")
    if args.write:
        result.write_bytes(local.read_bytes())
    elif local.read_bytes() != result.read_bytes():
        raise SystemExit("Different results, inspect " + str(local))
    print("Verified four full suites, two module runs and the project probe vectors.")


if __name__ == "__main__":
    main()
