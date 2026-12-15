"""Integration tests for full-project analysis and self-analysis."""

from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from codeatlas.analyzer import analyze_project


class AnalyzerIntegrationTests(unittest.TestCase):
    """Verify project discovery, relative imports, TYPE_CHECKING, and self-analysis."""

    def test_src_layout_relative_imports_and_type_checking(self) -> None:
        """Relative imports resolve cleanly and TYPE_CHECKING edges stay isolated by default."""
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            pkg = root / "src" / "demo"
            sub = pkg / "sub"
            sub.mkdir(parents=True)

            (pkg / "__init__.py").write_text('"""Demo package."""\n', encoding="utf-8")
            (sub / "__init__.py").write_text('"""Sub package."""\n', encoding="utf-8")
            (pkg / "models.py").write_text(
                '''"""Models."""
from typing import TYPE_CHECKING
if TYPE_CHECKING:
    from .service import Service

class Item:
    """Item entity."""
''',
                encoding="utf-8",
            )
            (pkg / "service.py").write_text(
                '''"""Service layer."""
import json
from .models import Item
from .sub import helper

class Service:
    """Service class."""
    def work(self) -> int:
        """Return item count."""
        return len(json.dumps(helper.make_value())) + (1 if Item else 0)
''',
                encoding="utf-8",
            )
            (sub / "helper.py").write_text(
                '''"""Helper utilities."""
def make_value() -> dict[str, int]:
    """Return payload."""
    return {"ok": 1}
''',
                encoding="utf-8",
            )
            (pkg / "broken.py").write_text("def oops(:\n", encoding="utf-8")

            report = analyze_project(root)
            self.assertEqual(len(report.skipped_files), 1)
            self.assertEqual(report.cycles, [])
            by_name = {m.module_name: m for m in report.modules}
            self.assertIn("demo.service", by_name)
            self.assertEqual(by_name["demo.service"].external_imports, ["json"])
            self.assertEqual(by_name["demo.service"].internal_imports, ["demo.models", "demo.sub.helper"])
            self.assertEqual(by_name["demo.models"].type_checking_imports, ["demo.service"])
            self.assertGreater(by_name["demo.service"].maintainability_index, 0.0)
            self.assertEqual(len(by_name["demo.service"].classes), 1)

            cached = analyze_project(root, use_cache=True)
            cached_again = analyze_project(root, use_cache=True)
            self.assertEqual(cached.to_dict(), cached_again.to_dict())

            with_tc = analyze_project(root, include_type_checking=True)
            self.assertEqual(len(with_tc.cycles), 1)
            self.assertEqual(with_tc.cycles[0].modules, ["demo.models", "demo.service"])

    def test_self_analysis_passes_quality_bar(self) -> None:
        """CodeAtlas itself maintains zero circular imports and strong docstring coverage."""
        repo_root = Path(__file__).resolve().parents[1]
        report = analyze_project(repo_root / "src")
        self.assertEqual(report.cycles, [])
        self.assertEqual(report.skipped_files, [])
        self.assertEqual(report.docstring_coverage, 100.0)
        self.assertGreaterEqual(report.health_score, 85)


if __name__ == "__main__":
    unittest.main()
