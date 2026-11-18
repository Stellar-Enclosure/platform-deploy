import copy
import json
import tempfile
import unittest
from pathlib import Path

from scripts.evidence.scrub import EvidenceError, publish, sanitize


class EvidenceScrubTest(unittest.TestCase):
    def setUp(self):
        self.record = {
            "schemaVersion": 1,
            "provenance": {"step": 1, "mode": "offline", "source": "platform-preflight", "testIds": ["TEST-010"]},
            "observations": [{"kind": "Chart", "name": "cilium", "status": "verified",
                              "sha256": "a" * 64, "internalNote": "irrelevant extra field"}],
        }

    def test_provenance_and_allowlisted_metadata_are_retained(self):
        output = sanitize(self.record)
        self.assertEqual(output["provenance"], self.record["provenance"])
        self.assertEqual(output["observations"][0]["sha256"], "a" * 64)
        self.assertNotIn("internalNote", output["observations"][0])
        self.assertIn("internalNote", self.record["observations"][0])

    def test_missing_provenance_is_rejected(self):
        for field in ("step", "mode", "source", "testIds"):
            fixture = copy.deepcopy(self.record)
            del fixture["provenance"][field]
            with self.subTest(field=field), self.assertRaises(EvidenceError):
                sanitize(fixture)

    def test_sensitive_fields_and_text_are_rejected_even_inside_unselected_content(self):
        fixture = Path(__file__).with_name("fixtures") / "evidence-sensitive.json"
        for sample in json.loads(fixture.read_text(encoding="utf-8")):
            with self.subTest(sample=sample["case"]), self.assertRaises(EvidenceError):
                sanitize(self.record | {"diagnostic": sample["value"]})

    def test_cannot_smuggle_sensitive_values_through_approved_fields(self):
        self.record["observations"][0]["name"] = "Bearer synthetic-secret"
        with self.assertRaises(EvidenceError):
            sanitize(self.record)

    def test_failed_batch_creates_no_publication(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            raw = root / "raw"
            raw.mkdir()
            (raw / "good.json").write_text(json.dumps(self.record), encoding="utf-8")
            (raw / "bad.json").write_text(json.dumps({"cookie": "synthetic-session"}), encoding="utf-8")
            out = root / "accepted"
            with self.assertRaises(EvidenceError):
                publish(raw, out)
            self.assertFalse(out.exists())

    def test_acceptance_requires_structured_json(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            raw = root / "raw"
            raw.mkdir()
            (raw / "config_dump.txt").write_text("raw diagnostic", encoding="utf-8")
            with self.assertRaises(EvidenceError):
                publish(raw, root / "accepted")


if __name__ == "__main__":
    unittest.main()
