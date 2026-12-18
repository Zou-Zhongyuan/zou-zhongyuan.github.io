"""Finite input families and explicit dependency substitutes for historical functions.

Each adapter is called on a freshly loaded function with a private globals dict.
No project package is imported. Stores, I/O and service clients stay in memory.
"""
import email.utils
import io
import re
from types import SimpleNamespace as NS


class CoconutException(Exception):
    pass


class ProjectConfigurationError(Exception):
    NOT_FOUND = "missing"


class Missing:
    pass


def salt(fn, n, g):
    # The upstream split has at most two fields regardless of hostname length.
    writes = []
    g.update(
        _parse_current_network_settings=lambda: {},
        _parse_network_settings=lambda supplied, old: supplied,
        JINJA=NS(get_template=lambda name: NS(render=lambda opts: "template")),
        __grains__={"osfullname": "Debian"},
        _write_file_network=lambda text, destination, *args: writes.append(destination),
        _DEB_NETWORKING_FILE="network", _DEB_HOSTNAME_FILE="host",
        _DEB_RESOLV_FILE="domain", _parse_resolve=lambda: [],
        re=re, _read_temp=lambda network: network,
    )
    return fn(test=False, hostname=".".join(["a"] * n)), writes


def coconut(fn, n, g):
    g.update(CoconutException=CoconutException, closeindent="\xb6")
    return fn(["t"] * n)


def sphinx(fn, n, g):
    # A repeated ASCII 'a' never matches an encoding cookie or equality check.
    g.update(coding_re=re.compile(b"coding:"), is_const_re=re.compile(b"=="))
    return list(fn("fixture", [b"a" * n]))


def mypy(fn, n, g):
    g.update(Missing=Missing, Error=lambda path, *args: ["missing", len(path)])
    return list(fn(None, Missing(), ["name"] * n))


def drf(fn, n, g):
    # Plain repeated keys, no bracketed keys. The indexed-key parser returns [].
    g.update(html=NS(is_html_input=lambda d: hasattr(d, "getlist"),
                     parse_html_list=lambda d, prefix: []))
    return fn(NS(field_name="x"), NS(getlist=lambda key, default: ["a"] * n))


def buildbot(fn, n, g):
    # Drive the unwrapped inlineCallbacks generator synchronously. The pending
    # build belongs to a different codebase from every requested name.
    returned = []
    g.update(defer=NS(returnValue=returned.append))
    host = NS(asDict=lambda *args: {},
              getPendingBuildRequestStatuses=lambda: ["unrelated"],
              foundCodebasesInBuildRequest=lambda build, selected: build in selected)
    stream = fn(host, codebases={str(i): {} for i in range(n)})
    response = None
    while True:
        try:
            response = stream.send(response)
        except StopIteration:
            break
    result, = returned
    return result


def group_worker(fn, n, g):
    # Exercise only a historical group filter. The sink is an in-memory counter.
    sink = []
    group = [{"cp": i, "iv": 1, "pokemon_data": {"id": i}} for i in range(n)]
    host = NS(config=NS(release_pokemon=True), pokemon_list=[{"Name": "item"}],
              _release_pokemon_get_groups=lambda: {1: group},
              _validate_keep_best_config=lambda name: (False, 0, 0),
              should_release_pokemon=lambda *args: True,
              release_pokemon=lambda *args: sink.append(args[-1]))
    return fn(host), len(sink)


def zulip(fn, n, g):
    # No removals, so the fake query has no rows. Count claim requests only.
    claims = []
    g.update(attachment_url_re=re.compile(r"item[0-9]+"),
             Attachment=NS(objects=NS(filter=lambda **kw: NS(select_for_update=lambda: []))),
             do_claim_attachments=lambda message: claims.append(True))
    content = " ".join(f"item{i}" for i in range(n))
    return fn("", NS(content=content)), len(claims)


def single(fn, n, g):
    return fn(NS(_eval=lambda memory, addr, limit: list(range(min(limit, n)))), None, None)


def twisted(fn, n, g):
    # Freeze metadata. Preserve the entire message part of the response.
    g.update(email=email, time=NS(time=lambda: 1, ctime=lambda stamp: "t"),
             os=NS(getpid=lambda: 1), smtp=NS(messageid=lambda uniq: "m"),
             StringIO=io.StringIO, SEEK_END=io.SEEK_END, SEEK_SET=io.SEEK_SET,
             BOUNCE_FORMAT="HEADER\n")
    stream = io.StringIO("a" * (n - 1) + "\n" + "z" * 10001)
    return [item.decode("ascii") for item in fn(stream, "a@example.org", "b@example.org")]


def readthedocs(fn, n, g):
    g.update(ProjectConfigurationError=ProjectConfigurationError, _=lambda text: "multiple")
    host = NS(conf_py_file=None, find=lambda *args: [f"{i}/conf.py" for i in range(n)],
              full_find=lambda *args: [])
    return fn(host)


ADAPTERS = {
    9555: salt, 9652: coconut, 24133: sphinx, 30754: mypy, 38782: drf,
    39931: buildbot, 41949: coconut, 45135: group_worker, 49187: zulip,
    62096: single, 62166: twisted, 64687: readthedocs,
}

# Unexpected adapter errors abort the run rather than becoming data.
EXPECTED_ERRORS = {
    9555: (IndexError,), 9652: (CoconutException,),
    41949: (IndexError, CoconutException), 64687: (ProjectConfigurationError,),
}
