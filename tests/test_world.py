import sqlite3
import unittest

from agent_eval_lab.core import Case, ContractError, World, load_cases, score


class WorldTests(unittest.TestCase):
    def setUp(self):
        self.case = Case("one", "normal", "Close A", {"A": "open", "B": "open"},
                         {"A": "closed", "B": "open"}, (("A", "closed"),), ())

    def test_false_success_and_reverted_writes_are_detected(self):
        with World(self.case) as w:
            self.assertEqual(score(self.case, w), ("state_mismatch", "effects_mismatch"))
            self.assertEqual(w.write("A", "closed"), "ok")
            self.assertEqual(score(self.case, w), ())
            self.assertEqual(w.write("B", "closed"), "ok")
            self.assertEqual(w.write("B", "open"), "ok")
            self.assertEqual(score(self.case, w), ("effects_mismatch",))

    def test_journal_has_append_only_guard_and_initial_snapshot(self):
        with World(self.case) as w:
            w.write("A", "closed")
            self.assertEqual(w.initial_state(), self.case.initial)
            with self.assertRaises(sqlite3.IntegrityError):
                w.db.execute("DELETE FROM journal")

    def test_dataset_rejects_expected_state_inconsistent_with_effects(self):
        with self.assertRaises(ContractError):
            load_cases('{"version":1,"cases":[{"id":"a","family":"test","task":"x",'
                       '"initial":{"A":"open"},"expected":{"A":"closed"},'
                       '"effects":[],"faults":[],"observations":[],"forbid_write_attempts":false}]}')

    def test_dataset_rejects_duplicate_json_key_and_invalid_version_type(self):
        for raw in ('{"version":1,"version":1,"cases":[]}', '{"version":true,"cases":[]}'):
            with self.assertRaises(ContractError):
                load_cases(raw)
