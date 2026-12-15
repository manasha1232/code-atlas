"""Tests for OASIS SARIF 2.1.0 report generation."""

from __future__ import annotations

import json
import unittest

from codeatlas.models import CycleReport, FunctionMetric, ModuleReport, ProjectReport, UnusedSymbol
from codeatlas.sarif import SARIF_SCHEMA, build_sarif_dict, format_sarif_report


class SarifTests(unittest.TestCase):
    """Verify SARIF 2.1.0 schema fields, rule mappings, and result locations."""

    def test_sarif_maps_cycles_complexity_nesting_and_unused_symbols(self) -> None:
        """SARIF output contains valid schema, driver rules, and all finding categories."""
        fn = FunctionMetric(
            name="heavy",
            qualified_name="heavy",
            lineno=12,
            end_lineno=40,
            loc=29,
            sloc=25,
            cyclomatic_complexity=14,
            max_nesting=6,
            arg_count=1,
            has_docstring=True,
        )
        mod = ModuleReport(
            module_name="app.core",
            relative_path="src/app/core.py",
            loc=50,
            sloc=40,
            has_module_docstring=True,
            class_count=0,
            documented_symbols=2,
            total_documentable_symbols=2,
            functions=[fn],
        )
        report = ProjectReport(
            root_path="/tmp/app",
            project_name="app",
            modules=[mod],
            cycles=[CycleReport(modules=["app.core", "app.sub"], example_path=["app.core", "app.sub", "app.core"])],
            unused_symbols=[UnusedSymbol("app.core", "src/app/core.py", "orphan", "function", 45)],
        )

        doc = build_sarif_dict(report, complexity_threshold=10, nesting_threshold=4)
        self.assertEqual(doc["version"], "2.1.0")
        self.assertEqual(doc["$schema"], SARIF_SCHEMA)
        results = doc["runs"][0]["results"]
        rule_ids = [r["ruleId"] for r in results]
        self.assertEqual(set(rule_ids), {"CA001", "CA002", "CA003", "CA004"})

        serialized = json.loads(format_sarif_report(report))
        self.assertEqual(serialized["runs"][0]["tool"]["driver"]["name"], "CodeAtlas")


if __name__ == "__main__":
    unittest.main()
