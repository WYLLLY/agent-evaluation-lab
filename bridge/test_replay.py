"""Bridge contract with invented inputs, not an upstream run."""

import unittest
from replay import BOOL_FIELDS, FIXED, check, unique_object


class BridgeTest(unittest.TestCase):
    def evidence(self):
        return {
            **FIXED,
            "task_state": "succeeded",
            "effect_count": 1,
            "invocation_count": 1,
            **dict.fromkeys(BOOL_FIELDS, True),
        }

    def test_exact_effect(self):
        self.assertEqual(check(self.evidence()), ("pass", []))

    def test_duplicate_effect_and_bad_journal_fail(self):
        status, reasons = check(dict(self.evidence(), effect_count=2, journal_agrees=False))
        self.assertEqual(status, "fail")
        self.assertEqual(len(reasons), 2)

    def test_incomplete_or_wrong_provenance(self):
        self.assertEqual(check(dict(self.evidence(), source_commit="unrecognized"))[0], "invalid")
        self.assertEqual(check(dict(self.evidence(), effect_count=True))[0], "invalid")
        evidence = self.evidence()
        del evidence["journal_agrees"]
        self.assertEqual(check(evidence)[0], "invalid")

    def test_reject_duplicate_keys(self):
        with self.assertRaises(ValueError):
            unique_object([("effect_count", 1), ("effect_count", 1)])
