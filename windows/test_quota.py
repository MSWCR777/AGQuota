import json
import unittest
from quota import parse


class QuotaTest(unittest.TestCase):
    def test_groups(self):
        groups = [{"name": "Gemini Models", "buckets": [
            {"window": "weekly", "remaining_fraction": 0.52},
            {"id": "five-hour", "remaining_fraction": 0}
        ]}, {"name": "Claude and GPT models", "buckets": [
            {"window": "5h", "remaining_fraction": 1}
        ]}]
        raw = json.dumps({"command": {"data": {"groups": groups}}})
        self.assertEqual(parse(raw), [
            ("Gemini", {"7d": ("52%", "—"), "5h": ("0%", "—")}),
            ("Claude & GPT", {"5h": ("100%", "—")})])

    def test_empty(self):
        with self.assertRaises(ValueError):
            parse('{"command":{"data":{"groups":[]}}}')
