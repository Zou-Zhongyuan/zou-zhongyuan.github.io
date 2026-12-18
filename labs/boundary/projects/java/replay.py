"""Rebuild the historical Java projects and trace independent API calls."""
import argparse
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
import json
import os
from pathlib import Path
import platform
import re
import shutil
import subprocess
import tarfile
import tempfile
import xml.etree.ElementTree as ET

HERE = Path(__file__).resolve().parent
PINS = json.loads((HERE / "pins.json").read_bytes())
RESULTS = HERE / "observations.json"
HOST = platform.system() + "-" + platform.machine() + ".tgz"
CENTRAL = "https://repo.maven.apache.org/maven2/"
INPUTS = {"GCViewer": (-1, 0, 1), "Jackson": (1, 2, 3), "Joda": (5, 6, 7)}


def require(condition, message):
    if not condition:
        raise ValueError(message)


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def inventory():
    lock = HERE / "central.sha256"
    require(digest(lock) == PINS["central_sha256"], "Maven lock changed")
    for row in lock.read_text().splitlines():
        checksum, name = row.split("  ")
        require(re.fullmatch(r"[A-Za-z0-9._/+-]+\.(pom|jar)", name) and
                not name.startswith("/") and ".." not in name, name)
        yield name, checksum


def fetch(cache, download):
    def obtain(item):
        name, spec = item
        dest = cache / name
        if not dest.exists() and download:
            dest.parent.mkdir(parents=True, exist_ok=True)
            with tempfile.NamedTemporaryFile(dir=dest.parent, delete=False) as f:
                tmp = Path(f.name)
            try:
                subprocess.run(["curl", "-q", "-fsSL", "--http1.1", "--retry-all-errors", "--proto", "=https", "--retry", "3",
                                "--max-time", "300", spec["url"], "-o", tmp], check=True)
                require(digest(tmp) == spec["sha256"], "Unexpected download " + name)
                tmp.replace(dest)
            finally:
                tmp.unlink(missing_ok=True)
        require(dest.is_file() and digest(dest) == spec["sha256"], "Missing or changed " + name)

    items = {name: spec for name, spec in PINS["tools"].items() if "metadata" not in spec}
    require(HOST in PINS["tools"], "Pinned host required, see README")
    items[HOST] = PINS["tools"][HOST]
    for key, project in PINS["projects"].items():
        for side in ("parent", "change"):
            items[f"{key}-{side}.tgz"] = project[side]
    for name, checksum in inventory():
        items["central/" + name] = {"url": CENTRAL + name, "sha256": checksum}
    with ThreadPoolExecutor(6) as pool:
        list(pool.map(obtain, items.items()))


def extract(archive, dest):
    dest.mkdir()
    with tarfile.open(archive) as tar:
        tar.extractall(dest, filter="data")
    root, = dest.iterdir()
    return root


def report(root, exit_code, log):
    files = sorted((root / "target/surefire-reports").glob("TEST-*.xml"))
    ids, failures = [], []
    totals = dict(tests=0, failures=0, errors=0, skipped=0)
    for file in files:
        suite = ET.parse(file).getroot()
        for key in totals:
            totals[key] += int(suite.attrib[key])
        for case in suite.findall("testcase"):
            name = case.attrib["classname"] + "#" + case.attrib["name"]
            ids.append(name)
            for failure in case.findall("failure"):
                failures.append([name, failure.get("message", "")])
    require(files and totals["tests"] == len(ids) and totals["failures"] == len(failures),
            "Incomplete Surefire output")
    require(not totals["errors"] and not totals["skipped"] and exit_code == int(bool(failures)),
            "Inspect build failures and skips")
    signature = sha256("\n".join(sorted(ids)).encode()).hexdigest()
    compiles = [int(n) for n in re.findall(r"Compiling (\d+) source files", log)]
    return dict(totals, failed=sorted(failures), reports=len(files), exit=exit_code,
                distinct_ids=len(set(ids)), test_ids_sha256=signature, compile_counts=compiles)


def execute(cache, run):
    home = extract(cache / HOST, run / "jdk")
    if platform.system() == "Darwin":
        home /= "Contents/Home"
    maven = extract(cache / "mvn.tgz", run / "maven")
    for name, _ in inventory():
        dest = run / "repo" / name
        dest.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(cache / "central" / name, dest)
    for d in ("home", "tmp", "spi/META-INF/services", "ext", "tracer"):
        (run / d).mkdir(parents=True)
    env = dict(HOME=str(run / "home"), TMPDIR=str(run / "tmp"), USER="runner",
               JAVA_HOME=str(home), PATH=f"{home}/bin:{maven}/bin:/usr/bin:/bin",
               TZ="UTC", LC_ALL="en_US.UTF-8", MAVEN_SKIP_RC="1",
               JAVA_TOOL_OPTIONS=f'-Duser.home="{run}/home" -Djava.io.tmpdir="{run}/tmp" '
               "-Duser.timezone=UTC -Duser.language=en -Duser.country=US "
               "-Djava.awt.headless=true -Dfile.encoding=UTF-8")

    def command(*args, cwd=run, log=None):
        result = subprocess.run(args, cwd=cwd, env=env, capture_output=True,
                                text=True, encoding="utf-8", errors="replace", timeout=240)
        if log:
            text = result.stdout + result.stderr
            (run / log).write_text(text)
            return result.returncode, text
        require(result.returncode == 0, result.stdout[-600:] + result.stderr[-1000:])
        return result.stdout.splitlines()

    tools = home / "lib/tools.jar"
    command("javac", "-cp", tools, "-d", "tracer", HERE / "Trace.java")
    command("javac", "-d", "spi", HERE / "ZoneFixture.java")
    (run / "spi/META-INF/services/java.text.spi.DateFormatSymbolsProvider").write_text("ZoneFixture\n")
    command("jar", "cf", "ext/fixture.jar", "-C", "spi", ".")

    def probes(key, project, root):
        cp = str(root / "target/classes")
        if key == "Jackson":
            for name, version in (("jackson-core", "2.4.4"), ("jackson-annotations", "2.4.0")):
                cp += f":{run}/repo/com/fasterxml/jackson/core/{name}/{version}/{name}-{version}.jar"
        target = project["file"].split("/java/")[1][:-5].replace("/", ".")
        lines = list(project["sites"].values())
        driver = key + "Probe"
        output = root / "probe"
        output.mkdir()
        command("javac", "-cp", cp, "-d", output, HERE / (driver + ".java"))
        records = []
        for n in INPUTS[key]:
            options = ["-cp", f"{output}:{cp}"]
            main = [driver] if key == "Joda" else [driver, str(n)]
            if key == "Joda" and n != 7:
                options += [f"-Djava.ext.dirs={run}/ext:{home}/jre/lib/ext",
                            "-Djava.locale.providers=SPI,JRE", f"-Dfixture.width={n}"]
            direct = command("java", *options, *main)
            traced = command("java", "-cp", f"tracer:{tools}", "Trace",
                             " ".join(f'"{s}"' for s in options), " ".join(main), target,
                             ",".join(map(str, lines)), "2" if key == "GCViewer" else "1")
            reached = json.loads(traced[-1])
            require(reached == lines and traced[:-1] == direct, "Probe trace mismatch")
            records.append(dict(input=n, stdout=direct, lines=reached))
        return records

    results = {}
    for key, project in PINS["projects"].items():
        results[key] = {}
        for side, expression in zip(("parent", "change"), project["expressions"]):
            label = f"{key}-{side}"
            root = extract(cache / (label + ".tgz"), run / label)
            source = root / project["file"]
            require(digest(source) == project[side]["source_sha256"], "Unexpected source")
            contents = source.read_text().splitlines()
            for line in project["sites"].values():
                require(expression in contents[line-1], f"Wrong expression at {line}")
            if key == "CommonsLang":
                cp = f"{cache}/ant-1.10.15.jar:{cache}/ant-launcher-1.10.15.jar:{tools}"
                rc, log = command("java", "-cp", cp, "org.apache.tools.ant.Main",
                                  "-Dant.build.javac.source=1.3", f"-Djunit.jar={cache}/junit-3.7.jar",
                                  "test", cwd=root, log=label + ".log")
                error = "no suitable method found for format(long,String,boolean)"
                require(rc == 1 and error in log, "Unexpected Commons Lang outcome")
                results[key][side] = {"exit": rc, "compile_error": error, "tests": None}
                continue
            if key == "Jackson":
                pom = root / "pom.xml"
                text = pom.read_text()
                dep = "<artifactId>jackson-core</artifactId>\n      <version>2.4.4-SNAPSHOT</version>"
                require(text.count(dep) == 1, "Unexpected core version")
                pom.write_text(text.replace(dep, dep.replace("-SNAPSHOT", "")))
            rc, log = command("mvn", "-B", "-o", "-ntp", f"-Dmaven.repo.local={run}/repo",
                              "test", cwd=root, log=label + ".log")
            entry = report(root, rc, log)
            entry["probes"] = probes(key, project, root)
            results[key][side] = entry
            print(label, entry["tests"], "runs,", entry["failures"], "failures", flush=True)
    return results


def check(data):
    from verify import verify
    verify(data, PINS, HERE, list(inventory()))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--check", action="store_true")
    mode.add_argument("--replay", type=Path, metavar="CACHE")
    parser.add_argument("--download", action="store_true")
    parser.add_argument("--record", action="store_true")
    args = parser.parse_args()
    if args.check:
        if args.download or args.record:
            parser.error("Use --replay with --download or --record")
        check(json.loads(RESULTS.read_bytes()))
        return
    cache = args.replay.resolve()
    require(not cache.is_relative_to(HERE.parents[3]), "Use a cache outside the site")
    cache.mkdir(parents=True, exist_ok=True)
    fetch(cache, args.download)
    run = Path(tempfile.mkdtemp(prefix="run-", dir=cache))
    print("Full logs and trees:", run, flush=True)
    data = execute(cache, run)
    content = (json.dumps(data, sort_keys=True, indent=2) + "\n").encode()
    (run / RESULTS.name).write_bytes(content)
    check(data)
    if args.record:
        RESULTS.write_bytes(content)
    else:
        require(content == RESULTS.read_bytes(), "Observations differ")


if __name__ == "__main__":
    main()
