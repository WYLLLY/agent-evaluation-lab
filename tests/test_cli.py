import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

from agent_eval_lab.__main__ import main

from agent_eval_lab.core import ContractError, load_cases
from agent_eval_lab.reporting import compare
from agent_eval_lab.runner import run_suite

ROOT = Path(__file__).resolve().parents[1]
DATASET = ROOT / "fixtures/scenarios.v1.json"


class ReportTests(unittest.TestCase):
    def setUp(self):
        self.cases, self.fingerprint = load_cases(DATASET.read_text())

    def reports(self):
        return [run_suite(self.cases, self.fingerprint, x) for x in ("baseline", "candidate")]

    def test_comparison_rejects_duplicate_missing_spoofed_and_mismatched_results(self):
        for kind in ("missing", "duplicate", "fake", "fingerprint", "invalid-type"):
            with self.subTest(kind=kind):
                left, right = self.reports()
                if kind == "missing":
                    left["cases"].pop()
                    right["cases"].pop()
                elif kind == "duplicate":
                    right["cases"][0] = right["cases"][1]
                elif kind == "fake":
                    right["cases"][0]["trace"] = []
                elif kind == "fingerprint":
                    right["identity"]["dataset"] = "0" * 64
                else:
                    right["cases"][0]["trace"] = [{}]
                with self.assertRaises(ContractError):
                    compare(left, right, self.cases, self.fingerprint)

    def test_rejects_relabelled_scripted_run(self):
        left, right = self.reports()
        right["strategy"] = "no-op"
        with self.assertRaisesRegex(ContractError, "declared strategy"):
            compare(left, right, self.cases, self.fingerprint)

    def test_required_case_floor_rejects_equal_failures(self):
        baseline, _ = self.reports()
        failing = next(row["id"] for row in baseline["cases"] if row["status"] == "fail")
        verdict = compare(
            baseline, baseline, self.cases, self.fingerprint, required_pass=(failing,)
        )
        self.assertEqual(verdict["gate"], "regression")
        self.assertEqual(verdict["required_failures"], [failing])
        self.assertEqual(verdict["candidate"]["failed"], 10)

    def test_input_limits_reject_oversized_files_without_writing_output(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            large, output = root / "input.json", root / "out.json"
            large.write_text("   {}")
            with patch("agent_eval_lab.__main__.MAX_DATASET_BYTES", 4):
                self.assertEqual(main(["run", "--dataset", str(large), "--strategy",
                                       "baseline", "--output", str(output)]), 2)
            with patch("agent_eval_lab.__main__.MAX_REPORT_BYTES", 4):
                self.assertEqual(main(["compare", str(large), str(large),
                                       "--json", str(output)]), 2)
            self.assertFalse(output.exists())

    def test_positive_negative_and_bad_evidence_through_entrypoint(self):
        def cli(*args):
            return subprocess.run([sys.executable, "-m", "agent_eval_lab", *map(str, args)],
                                  cwd=ROOT, capture_output=True, text=True, timeout=10)
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            left, right, noop = (root / f"{n}.json" for n in ("left", "right", "noop"))
            for strategy, dest in (("baseline", left), ("candidate", right), ("no-op", noop)):
                got = cli("run", "--strategy", strategy, "--output", dest)
                self.assertEqual(got.returncode, 0, got.stderr)
            md, data = root / "comparison.md", root / "comparison.json"
            ok = cli("compare", left, right, "--markdown", md, "--json", data)
            self.assertEqual(ok.returncode, 0, ok.stderr)
            self.assertIn("14/14", md.read_text())
            self.assertIn("improved", {change["change"] for change in json.loads(data.read_text())["cases"]})
            bad = cli("compare", right, noop)
            self.assertEqual(bad.returncode, 1, bad.stderr)
            self.assertIn("regression", bad.stdout)
            noop.write_text("{}")
            invalid = cli("compare", right, noop)
            self.assertEqual(invalid.returncode, 2, invalid.stderr)
            self.assertIn("invalid", invalid.stderr)
