"""Run via python -c at an upstream root so imports resolve to the pinned project."""
from hashlib import sha256
import io
import json
from pathlib import Path
import subprocess
import sys
import tempfile


def drf():
    from tests.conftest import pytest_configure
    pytest_configure()
    from django.http import QueryDict
    from rest_framework import serializers

    class Probe(serializers.Serializer):
        x = serializers.ListField()

    for n in range(101):
        form = QueryDict("&".join(["x=a"] * n))
        serializer = Probe(data=form)
        field = serializer.fields["x"].get_value(form)
        if not serializer.is_valid() or serializer.validated_data["x"] != field:
            raise RuntimeError("Serializer and field disagree at n=%d" % n)
        yield field


def sphinx():
    # Compatibility copy of the *entire* utility. The guard and all checks stay intact.
    code = Path("utils/check_sources.py").read_bytes()
    edits = [(b"import cStringIO", b"import io as cStringIO"),
             (b"name_mail_re = r", b"name_mail_re = br")]
    for old, new in edits:
        if code.count(old) != 1:
            raise RuntimeError("Unknown checker utility")
        code = code.replace(old, new)
    with tempfile.TemporaryDirectory() as tmp:
        script = Path(tmp) / "check_sources.py"
        script.write_bytes(code)
        folder = Path(tmp) / "inputs"
        folder.mkdir()
        files = {}
        for n in range(101):
            file = folder / ("%03d.py" % n)
            file.write_bytes(b"a" * n)
            files[str(file) + ":1: line too long"] = n
        proc = subprocess.run([sys.executable, "-B", script, folder],
                              capture_output=True, text=True, timeout=30)
        lines = proc.stdout.splitlines()
        if proc.returncode != 1 or proc.stderr or lines.pop() != "%d errors found." % len(lines):
            raise RuntimeError("Unexpected checker summary")
        result = [[] for _ in range(101)]
        for line in lines:
            result[files[line]].append([1, "line too long"])
        return result


def twisted():
    from twisted.mail.bounce import generateBounce
    outputs = {}
    for offset in (0, 1):
        vector = []
        for n in range(1, 101):
            stream = io.StringIO("a" * (n - 1) + "\n" + "z" * 10001)
            stream.seek(offset)
            sender, target, data = generateBounce(stream, "a@example.org", "b@example.org")
            header, delimiter, body = data.partition(b"Final-Recipient: RFC822; b@example.org\n")
            if sender or target != b"a@example.org" or not header or not delimiter:
                raise RuntimeError("Unexpected bounce envelope or header")
            vector.append(sha256(body).hexdigest())
        outputs[str(offset)] = vector
    return outputs


if __name__ == "__main__":
    record = sys.argv[1]
    probes = {"24133": sphinx, "38782": lambda: list(drf()), "62166": twisted}
    print(json.dumps(probes[record]()))
