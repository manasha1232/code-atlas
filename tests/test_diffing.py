"""Tests for baseline comparison and regression detection."""

from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from codeatlas.diffing import compare_reports, format_diff_terminal, load_baseline_dict
from codeatlas.models import CycleReport, FunctionMetric, ModuleReport, ProjectReport


def _build_report(cc: int, cycles: list[CycleReport]) -> ProjectReport:
    """Create a synthetic `ProjectReport` for diff comparison tests."""
    fn = FunctionMetric(
        name="work",
        qualified_name="work",
        lineno=1,
        end_lineno=8,
        loc=8,
        sloc=7,
        cyclomatic_complexity=cc,
        max_nesting=1,
        arg_count=0,
        has_docstring=True,
    )
    mod = ModuleReport(
        module_name="core",
        relative_path="core.py",
        loc=10,
        sloc=8,
        has_module_docstring=True,
        class_count=0,
        documented_symbols=2,
        total_documentable_symbols=2,
        functions=[fn],
    )
    return ProjectReport(
        root_path="/tmp/app",
        project_name="app",
        modules=[mod],
        cycles=cycles,
    )


class DiffingTests(unittest.TestCase):
    """Verify regression detection, resolved cycles, and file validation."""

    def test_detects_regressions_and_improvements(self) -> None:
        """Detects added cycles / increased CC as regressions and resolved cycles cleanly."""
        baseline = _build_report(cc=3, cycles=[])
        worse = _build_report(
            cc=6,
            cycles=[CycleReport(modules=["a", "b"], example_path=["a", "b", "a"])],
        )
        diff_worse = compare_reports(baseline, worse)
        self.assertTrue(diff_worse.has_regressions)
        self.assertEqual(diff_worse.max_complexity_delta, 3)
        self.assertEqual(diff_worse.cycle_delta, 1)
        rendered = format_diff_terminal(diff_worse)
        self.assertIn("Added Circular Dependencies:", rendered)
        self.assertIn("Maintainability Delta:", rendered)

        better = _build_report(cc=3, cycles=[])
        diff_better = compare_reports(worse, better)
        self.assertFalse(diff_better.has_regressions)
        self.assertEqual(diff_better.cycle_delta, -1)
        self.assertIn("Resolved Circular Dependencies:", format_diff_terminal(diff_better))

    def test_load_baseline_dict_validates_file(self) -> None:
        """Rejects missing or malformed baseline JSON files."""
        with tempfile.TemporaryDirectory() as tmp:
            bad = Path(tmp) / "bad.json"
            bad.write_text('{"hello": "world"}', encoding="utf-8")
            with self.assertRaises(ValueError):
                load_baseline_dict(bad)
            with self.assertRaises(FileNotFoundError):
                load_baseline_dict(Path(tmp) / "none.json")


if __name__ == "__main__":
    unittest.main()
