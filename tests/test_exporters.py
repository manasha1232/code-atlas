"""Tests for Markdown, Mermaid, and CSV report exporters."""

from __future__ import annotations

import csv
import io
import unittest

from codeatlas.exporters import (
    format_csv_report,
    format_markdown_report,
    format_mermaid_graph,
)
from codeatlas.models import CycleReport, FunctionMetric, ModuleReport, ProjectReport


def _sample_report() -> ProjectReport:
    """Create a realistic `ProjectReport` containing a two-module cycle."""
    fn_a = FunctionMetric(
        name="run",
        qualified_name="run",
        lineno=4,
        end_lineno=10,
        loc=7,
        sloc=6,
        cyclomatic_complexity=4,
        max_nesting=2,
        arg_count=1,
        has_docstring=True,
    )
    mod_a = ModuleReport(
        module_name="pkg.alpha",
        relative_path="pkg/alpha.py",
        loc=12,
        sloc=10,
        has_module_docstring=True,
        class_count=0,
        documented_symbols=2,
        total_documentable_symbols=2,
        functions=[fn_a],
        internal_imports=["pkg.beta"],
        afferent_coupling=1,
        efferent_coupling=1,
        instability=0.5,
    )
    mod_b = ModuleReport(
        module_name="pkg.beta",
        relative_path="pkg/beta.py",
        loc=8,
        sloc=6,
        has_module_docstring=True,
        class_count=0,
        documented_symbols=1,
        total_documentable_symbols=1,
        internal_imports=["pkg.alpha"],
        afferent_coupling=1,
        efferent_coupling=1,
        instability=0.5,
    )
    return ProjectReport(
        root_path="/tmp/demo",
        project_name="demo",
        modules=[mod_a, mod_b],
        cycles=[CycleReport(modules=["pkg.alpha", "pkg.beta"], example_path=["pkg.alpha", "pkg.beta", "pkg.alpha"])],
    )


class ExporterTests(unittest.TestCase):
    """Verify Markdown, Mermaid, and CSV formatting."""

    def test_markdown_and_mermaid_include_cycles_and_tables(self) -> None:
        """Markdown and Mermaid exporters include hotspots and cycle styling."""
        report = _sample_report()
        md = format_markdown_report(report)
        self.assertIn("# CodeAtlas Report: `demo`", md)
        self.assertIn("Avg Maintainability", md)
        self.assertIn("## Circular Dependencies", md)
        self.assertIn("```mermaid", md)

        mermaid = format_mermaid_graph(report)
        self.assertIn("flowchart LR", mermaid)
        self.assertIn("-.->", mermaid)
        self.assertIn("linkStyle 0 stroke:#fb7185", mermaid)

    def test_csv_report_parses_cleanly(self) -> None:
        """CSV exporter produces valid header and module rows."""
        report = _sample_report()
        raw_csv = format_csv_report(report)
        rows = list(csv.DictReader(io.StringIO(raw_csv)))
        self.assertEqual(len(rows), 2)
        self.assertEqual(rows[0]["module_name"], "pkg.alpha")
        self.assertEqual(rows[0]["max_complexity"], "4")
        self.assertIn("maintainability_index", rows[0])


if __name__ == "__main__":
    unittest.main()
