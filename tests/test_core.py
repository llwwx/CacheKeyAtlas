import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from cachekeyatlas import analyze

ROOT = Path(__file__).resolve().parents[1] / "examples"
GOOD = json.loads((ROOT / "clean.json").read_text(encoding="utf-8"))
BAD = json.loads((ROOT / "flagged.json").read_text(encoding="utf-8"))


class AcceptanceTest(unittest.TestCase):
    def test_positive(self):
        self.assertTrue(analyze(GOOD, ROOT)["ok"])

    def test_negative(self):
        self.assertFalse(analyze(BAD, ROOT)["ok"])

    def test_deterministic(self):
        self.assertEqual(analyze(GOOD, ROOT), analyze(GOOD, ROOT))

    def test_cli_positive_negative(self):
        for name, code in [("clean", 0), ("flagged", 1)]:
            with self.subTest(name=name):
                p = subprocess.run(
                    [sys.executable, "-m", "cachekeyatlas", str(ROOT / (name + ".json")), "--json"],
                    capture_output=True,
                    text=True,
                )
                self.assertEqual(p.returncode, code, p.stderr)
                self.assertEqual(json.loads(p.stdout), analyze(GOOD if code == 0 else BAD, ROOT))

    def test_invalid_json(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "bad.json"
            p.write_text('{"x":1,"x":2}', encoding="utf-8")
            r = subprocess.run(
                [sys.executable, "-m", "cachekeyatlas", str(p), "--json"],
                capture_output=True,
                text=True,
            )
            self.assertEqual(r.returncode, 2)
            self.assertIn("duplicate JSON key", r.stderr)

    def test_canonical_order(self):
        self.assertEqual(analyze(GOOD, ROOT)["summary"]["collisions"], 0)

    def test_fragment(self):
        r = analyze(BAD, ROOT)
        self.assertEqual(r["summary"]["fragmented_requests"], 1)

    def test_no_payload_leak(self):
        r = analyze(BAD, ROOT)
        self.assertNotIn('"prompt"', json.dumps(r))

    def test_type_sensitive_key(self):
        x = {
            "records": [
                {"key": "same", "request": {"temperature": 1}},
                {"key": "same", "request": {"temperature": "1"}},
            ]
        }
        self.assertEqual(analyze(x, ROOT)["summary"]["collisions"], 1)
