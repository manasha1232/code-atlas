"""Tests for Shields-style SVG badge generation."""

from __future__ import annotations

import unittest

from codeatlas.badges import render_project_badge, render_svg_badge
from codeatlas.models import CycleReport, FunctionMetric, ModuleReport, ProjectReport


def _make_report(cc: int, cycles: int) -> ProjectReport:
    """Create a synthetic `ProjectReport` for badge rendering tests."""
    fn = FunctionMetric(
        name="run",
        qualified_name="run",
        lineno=1,
        end_lineno=4,
        loc=4,
        sloc=4,
        cyclomatic_complexity=cc,
        max_nesting=1,
        arg_count=0,
        has_docstring=True,
    )
    mod = ModuleReport(
        module_name="app",
        relative_path="app.py",
        loc=10,
        sloc=8,
        has_module_docstring=True,
        class_count=0,
        documented_symbols=2,
        total_documentable_symbols=2,
        functions=[fn],
    )
    cycle_list = [
        CycleReport(modules=["a", "b"], example_path=["a", "b", "a"])
        for _ in range(cycles)
    ]
    return ProjectReport(root_path="/tmp/app", project_name="app", modules=[mod], cycles=cycle_list)


class BadgeTests(unittest.TestCase):
    """Verify SVG escaping, threshold coloring, and metric formatting."""

    def test_render_svg_badge_escapes_xml(self) -> None:
        """XML-unsafe characters in badge text are escaped properly."""
        svg = render_svg_badge("a&b", "<ok>", "#10b981")
        self.assertIn("a&amp;b", svg)
        self.assertIn("&lt;ok&gt;", svg)
        self.assertIn("<svg", svg)

    def test_project_badges_cover_all_metrics(self) -> None:
        """Health, complexity, docs, and cycles badges emit expected labels and colors."""
        healthy = _make_report(cc=3, cycles=0)
        self.assertIn("100/100", render_project_badge(healthy, metric="health"))
        self.assertIn("#10b981", render_project_badge(healthy, metric="cycles"))
        self.assertIn("100.0%", render_project_badge(healthy, metric="docs"))

        unhealthy = _make_report(cc=20, cycles=2)
        self.assertIn("#ef4444", render_project_badge(unhealthy, metric="complexity"))
        self.assertIn("#ef4444", render_project_badge(unhealthy, metric="cycles"))

        with self.assertRaises(ValueError):
            render_project_badge(healthy, metric="unknown")


if __name__ == "__main__":
    unittest.main()
