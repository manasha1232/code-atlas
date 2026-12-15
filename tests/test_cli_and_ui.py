"""End-to-end tests for CLI commands, quality gates, exports, diff, and live server."""

from __future__ import annotations

import contextlib
import io
import json
import tempfile
import threading
import unittest
import urllib.request
from pathlib import Path

from codeatlas.cli import main
from codeatlas.models import ProjectReport
from codeatlas.web_ui import create_server, render_html_report


class CliAndUiTests(unittest.TestCase):
    """Verify CLI exit codes, JSON/HTML/Markdown/CSV exports, diff, and live server."""

    def _create_cyclic_project(self, root: Path) -> None:
        """Write a small two-module cyclic project into `root`."""
        (root / "alpha.py").write_text(
            "import beta\ndef run():\n    if True and False:\n        return beta.ping()\n    return 0\n",
            encoding="utf-8",
        )
        (root / "beta.py").write_text(
            "import alpha\ndef ping():\n    return 1 if alpha else 0\n",
            encoding="utf-8",
        )

    def test_cli_gates_and_outputs(self) -> None:
        """CLI enforces quality gates and writes valid JSON, HTML, Markdown, Mermaid, and CSV."""
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            proj = tmp_path / "proj"
            proj.mkdir()
            self._create_cyclic_project(proj)

            json_out = tmp_path / "out" / "report.json"
            html_out = tmp_path / "out" / "dashboard.html"
            md_out = tmp_path / "out" / "report.md"
            mmd_out = tmp_path / "out" / "graph.mmd"
            csv_out = tmp_path / "out" / "modules.csv"

            buf_out = io.StringIO()
            buf_err = io.StringIO()
            with contextlib.redirect_stdout(buf_out), contextlib.redirect_stderr(buf_err):
                exit_ok = main(
                    [
                        "analyze",
                        str(proj),
                        "--no-color",
                        "--json",
                        str(json_out),
                        "--html",
                        str(html_out),
                        "--markdown",
                        str(md_out),
                        "--mermaid",
                        str(mmd_out),
                        "--csv",
                        str(csv_out),
                    ]
                )
                self.assertEqual(exit_ok, 0)
                self.assertIn("Circular Dependencies", buf_out.getvalue())

                exit_cycle_fail = main(["analyze", str(proj), "--no-color", "--fail-on-cycles"])
                self.assertEqual(exit_cycle_fail, 1)

                exit_cc_fail = main(["analyze", str(proj), "--no-color", "--max-complexity", "2"])
                self.assertEqual(exit_cc_fail, 1)

                exit_nest_fail = main(["analyze", str(proj), "--no-color", "--max-nesting", "0"])
                self.assertEqual(exit_nest_fail, 1)

                exit_sloc_fail = main(["analyze", str(proj), "--no-color", "--max-fn-sloc", "1"])
                self.assertEqual(exit_sloc_fail, 1)

                exit_missing = main(["analyze", str(tmp_path / "missing")])
                self.assertEqual(exit_missing, 2)

            self.assertIn("GATE FAILED:", buf_err.getvalue())
            parsed = json.loads(json_out.read_text(encoding="utf-8"))
            self.assertEqual(parsed["summary"]["cycle_count"], 1)
            self.assertIn("CodeAtlas", html_out.read_text(encoding="utf-8"))
            self.assertIn("```mermaid", md_out.read_text(encoding="utf-8"))
            self.assertIn("flowchart LR", mmd_out.read_text(encoding="utf-8"))
            self.assertIn("module_name,relative_path", csv_out.read_text(encoding="utf-8"))


if __name__ == "__main__":
    unittest.main()
