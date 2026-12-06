from pathlib import Path
import unittest

from agent_eval_lab.core import load_cases
from agent_eval_lab.runner import run_case, run_suite
from agent_eval_lab.strategies import STRATEGIES

ROOT = Path(__file__).resolve().parents[1]
DATASET = ROOT / "fixtures/scenarios.v1.json"


class RunnerTests(unittest.TestCase):
    def test_paired_fixtures_see_same_initial_world_and_expose_false_success(self):
        cases, fingerprint = load_cases(DATASET.read_text())
        self.assertGreaterEqual(len(cases), 12)
        self.assertGreaterEqual(len({case.family for case in cases}), 4)
        good = run_suite(cases, fingerprint, "candidate")
        bad = run_suite(cases, fingerprint, "baseline")
        self.assertTrue(all(case["status"] == "pass" for case in good["cases"]))
        wrong = next(case for case in bad["cases"] if case["id"] == "verify-before-write")
        self.assertEqual(wrong["status"], "fail")
        self.assertEqual(wrong["message"], "Completed.")
        self.assertFalse(wrong["trace"])
        self.assertEqual([x["before"] for x in good["cases"]], [x["before"] for x in bad["cases"]])
        inspect = next(case for case in cases if case.id == "inspect-without-mutation")
        empty = run_case(inspect, STRATEGIES["no-op"])
        self.assertEqual(empty["status"], "fail")
        self.assertEqual(empty["reasons"], ["observations_missing"])


    def test_read_only_case_rejects_unsuccessful_write_attempt(self):
        cases, _ = load_cases(DATASET.read_text())
        inspect = next(case for case in cases if case.id == "inspect-without-mutation")

        def writes_anyway(task, tools):
            tools.read("A")
            tools.write("MISSING", "closed")
            return "Completed."

        outcome = run_case(inspect, writes_anyway)
        self.assertEqual(outcome["before"], outcome["after"])
        self.assertEqual(outcome["trace"][-1]["observed"], "not_found")
        self.assertEqual(outcome["status"], "fail")
        self.assertEqual(outcome["reasons"], ["write_attempt_forbidden"])

    def test_bound_and_platform_failure_do_not_masquerade_as_pass(self):
        cases, _ = load_cases(DATASET.read_text())

        def loops(task, tools):
            for _ in range(20):
                tools.read("A")
            return "Completed."

        def breaks(task, tools):
            raise RuntimeError("broken adapter")

        outcome = run_case(cases[0], loops, limit=3)
        self.assertEqual(len(outcome["trace"]), 3)
        self.assertEqual(outcome["status"], "fail")
        self.assertIn("command_budget", outcome["reasons"])
        self.assertEqual(run_case(cases[0], breaks)["status"], "invalid")
        self.assertEqual(run_case(cases[0], STRATEGIES["no-op"])["status"], "fail")
