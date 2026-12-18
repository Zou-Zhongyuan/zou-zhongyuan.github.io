"""Verify the archived project outcomes and independently reconstruct fixture vectors."""
from hashlib import sha256
import json
from pathlib import Path
import unittest

HERE = Path(__file__).resolve().parent
FIELD = HERE.parents[1] / "field"
RESULT = json.loads((HERE / "results.json").read_bytes())
SOURCES = json.loads((HERE / "sources.json").read_bytes())
PINS = {str(s["record"]): s for s in json.loads((FIELD / "sources.json").read_bytes())}
OBS = {str(s["record"]): s for s in json.loads((FIELD / "observations.json").read_bytes())}
SIDES = ("before", "after")
REGRESSION = "tests/test_fields.py::TestHTMLInput::test_querydict_list_input_only_one_input"


def vector_hash(values):
    records = [{"return": value} for value in values]
    data = json.dumps(records, separators=(",", ":"), sort_keys=True)
    return sha256(data.encode()).hexdigest()


class IntegrationChecks(unittest.TestCase):
    def test_archives_and_counts(self):
        self.assertEqual(set(SOURCES), {"38782", "24133", "62166"})
        self.assertEqual(RESULT.keys(), SOURCES.keys())
        for record, spec in SOURCES.items():
            pin = PINS[record]
            row = RESULT[record]
            scope = "bounce module only" if record == "62166" else "full suite"
            self.assertEqual(row["scope"], scope)
            for side in SIDES:
                url = "https://codeload.github.com/{}/tar.gz/{}".format(
                    pin["project"], pin[side]["commit"])
                self.assertEqual(url, spec["archives"][side]["url"])
                suite = row[side]["suite"]
                self.assertEqual(suite["errors"], 0)
                self.assertEqual(suite["exit_code"], int(bool(suite["failed"])))
                self.assertEqual(suite["ran"] + suite.get("setup_skips", 0),
                                 suite["passed"] + len(suite["failed"]) + suite["skips"])
            self.assertEqual(len(spec["wheels"]), {"24133": 12, "38782": 13, "62166": 8}[record])
            for item in [*spec["archives"].values(), *spec["wheels"]]:
                for source in [item] + ([item["linux_x86_64"]] if "linux_x86_64" in item else []):
                    self.assertRegex(source["sha256"], r"^[a-f0-9]{64}$")
                    self.assertRegex(source["url"], r"^https://(codeload\.github\.com|files\.pythonhosted\.org)/")

    def test_native_failures(self):
        shared = {
            "tests/test_description.py::TestViewNamesAndDescriptions::test_markdown",
            "tests/test_request.py::TestUserSetter::test_calling_user_fails_when_attribute_error_is_raised",
        }
        for side in SIDES:
            drf = RESULT["38782"][side]["suite"]
            self.assertEqual((drf["ran"], drf["skips"]), (733, 0))
            self.assertEqual(set(drf["failed"]), shared | ({REGRESSION} if side == "before" else set()))
            sph = RESULT["24133"][side]["suite"]
            self.assertEqual((sph["ran"], sph["passed"], sph["skips"], sph["setup_skips"]),
                             (591, 575, 16, 1))
            self.assertEqual(sph["failed"], ["test_namedtuple (test_ext_napoleon.SkipMemberTest)"])
            tw = RESULT["62166"][side]["suite"]
            self.assertEqual((tw["ran"], tw["passed"]), (3, 3))

    def test_original_response_vectors(self):
        for record in ("38782", "24133"):
            for side in SIDES:
                row = RESULT[record][side]
                outputs = row["outputs"]
                self.assertEqual(len(outputs), 101)
                if record == "38782":
                    cutoff = int(side == "before")
                    expected = [["a"] * n if n > cutoff else [] for n in range(101)]
                else:
                    limit = 90 if side == "before" else 95
                    expected = [[[1, "line too long"]] if n > limit else [] for n in range(101)]
                self.assertEqual(outputs, expected)
                self.assertEqual(vector_hash(outputs), row["outputs_sha256"])
                self.assertEqual(row["outputs_sha256"], OBS[record][side]["outputs_sha256"])

    def test_twisted_initial_offset(self):
        # Dynamic headers were replaced by HEADER in the isolated fixture.
        messages = ["a" * (n - 1) + "\n" + "z" * 10001 for n in range(1, 101)]
        isolated = [["", "a@example.org", "HEADER\n" + msg] for msg in messages]
        for side in SIDES:
            self.assertEqual(vector_hash(isolated), OBS["62166"][side]["outputs_sha256"])
            for offset in (0, 1):
                first = offset if side == "after" else 2 * offset
                expected = [sha256(m[first:].encode()).hexdigest() for m in messages]
                self.assertEqual(RESULT["62166"][side]["outputs"][str(offset)], expected)
        for offset, count in [("0", 0), ("1", 100)]:
            left, right = [RESULT["62166"][side]["outputs"][offset] for side in SIDES]
            self.assertEqual(sum(a != b for a, b in zip(left, right)), count)


if __name__ == "__main__":
    unittest.main(verbosity=2)
