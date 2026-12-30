"""Regressions for locale collision."""

import json
import unittest
from pathlib import Path

from cachekeyatlas import analyze

ROOT = Path(__file__).resolve().parents[1] / "examples"


def example(name="locale_collision"):
    return json.loads((ROOT / (name + ".json")).read_text(encoding="utf-8"))


class LocaleCollisionTests(unittest.TestCase):
    def test_published_report_and_input_stability(self):
        data = example()
        self.assertEqual(analyze(data, ROOT), example("locale_collision.report"))
        self.assertEqual(data, example())

    def explain(self, left, right):
        data = {
            "explain_collisions": True,
            "records": [{"key": "k", "request": x} for x in [left, right]],
        }
        a = analyze(data, ROOT)
        data["records"].reverse()
        self.assertEqual(a, analyze(data, ROOT))
        return a["details"]["collisions"][0]

    def test_escapes_type_changes_missing_keys_and_extra_index(self):
        item = self.explain({"a/b~": [1, True], "x": {"t": 2}}, {"a/b~": [1.0, 1, 4]})
        self.assertEqual(item["differing_paths"], ["/a~1b~0/0", "/a~1b~0/1", "/a~1b~0/2", "/x"])

    def test_distinguishes_signed_zero_and_root_change(self):
        self.assertEqual(self.explain([0.0], [-0.0])["differing_paths"], ["/0"])
        self.assertEqual(self.explain({}, [])["differing_paths"], [""])

    def test_bounded_explanation_without_values(self):
        item = self.explain({}, {str(i): "sensitive value" for i in range(23)})
        self.assertEqual(item["path_count"], 23)
        self.assertEqual(len(item["differing_paths"]), 20)
        self.assertNotIn("sensitive value", json.dumps(item))

    def test_boolean_switch_and_fragmentation(self):
        data = example()
        with self.assertRaises(ValueError):
            analyze(dict(data, explain_collisions=1), ROOT)
        data["records"][1]["key"] = "alternate"
        data["records"][1]["request"] = data["records"][0]["request"]
        got = analyze(data, ROOT)
        self.assertTrue(got["ok"])
        self.assertEqual(got["summary"]["fragmented_requests"], 1)
