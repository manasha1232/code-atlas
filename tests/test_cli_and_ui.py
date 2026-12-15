"""End-to-end tests for CLI commands, quality gates, exports, diff, badge, init, and live UI."""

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
    """Verify CLI exit codes, JSON/HTML/Markdown/CSV/SARIF/SVG exports, diff, and live server."""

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
        """CLI enforces gates and writes JSON, HTML, Markdown, Mermaid, CSV, SARIF, and badge."""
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
            sarif_out = tmp_path / "out" / "codeatlas.sarif"
            badge_out = tmp_path / "out" / "health.svg"

            buf_out = io.StringIO()
            buf_err = io.StringIO()
            with contextlib.redirect_stdout(buf_out), contextlib.redirect_stderr(buf_err):
                exit_ok = main(
                    [
                        "analyze",
                        str(proj),
                        "--no-color",
                        "--cache",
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
                        "--sarif",
                        str(sarif_out),
                        "--badge",
                        str(badge_out),
                    ]
                )
                self.assertEqual(exit_ok, 0)
                self.assertIn("Circular Dependencies", buf_out.getvalue())

                self.assertEqual(main(["analyze", str(proj), "--no-color", "--fail-on-cycles"]), 1)
                self.assertEqual(main(["analyze", str(proj), "--no-color", "--max-complexity", "2"]), 1)
                self.assertEqual(main(["analyze", str(proj), "--no-color", "--max-nesting", "0"]), 1)
                self.assertEqual(main(["analyze", str(proj), "--no-color", "--max-fn-sloc", "1"]), 1)
                self.assertEqual(main(["analyze", str(proj), "--no-color", "--min-mi", "99.9"]), 1)
                self.assertEqual(main(["analyze", str(tmp_path / "missing")]), 2)

            self.assertIn("GATE FAILED:", buf_err.getvalue())
            parsed = json.loads(json_out.read_text(encoding="utf-8"))
            self.assertEqual(parsed["summary"]["cycle_count"], 1)
            html_text = html_out.read_text(encoding="utf-8")
            self.assertIn("cc-hist-canvas", html_text)
            self.assertIn("Copy Mermaid", html_text)
            self.assertIn("```mermaid", md_out.read_text(encoding="utf-8"))
            self.assertIn("flowchart LR", mmd_out.read_text(encoding="utf-8"))
            self.assertIn("maintainability_index", csv_out.read_text(encoding="utf-8"))
            sarif_doc = json.loads(sarif_out.read_text(encoding="utf-8"))
            self.assertEqual(sarif_doc["version"], "2.1.0")
            self.assertIn("<svg", badge_out.read_text(encoding="utf-8"))

    def test_cli_badge_and_init_subcommands(self) -> None:
        """`badge` and `init` subcommands generate SVG badges and starter config files."""
        with tempfile.TemporaryDirectory() as tmp:
            proj = Path(tmp)
            (proj / "app.py").write_text('"""App."""\ndef ok():\n    """Ok."""\n    return 1\n', encoding="utf-8")
            badge_svg = proj / "badge.svg"

            buf = io.StringIO()
            err = io.StringIO()
            with contextlib.redirect_stdout(buf), contextlib.redirect_stderr(err):
                self.assertEqual(main(["init", str(proj)]), 0)
                self.assertTrue((proj / ".codeatlas.toml").is_file())
                self.assertEqual(main(["init", str(proj)]), 2)
                self.assertEqual(main(["init", str(proj), "--force"]), 0)
                self.assertEqual(main(["badge", str(proj), "--metric", "docs", "-o", str(badge_svg)]), 0)

            self.assertIn("100.0%", badge_svg.read_text(encoding="utf-8"))

    def test_cli_diff_subcommand(self) -> None:
        """CLI `diff` compares baseline snapshot and flags regressions cleanly."""
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            proj = tmp_path / "proj"
            proj.mkdir()
            (proj / "app.py").write_text('"""App."""\ndef ok():\n    """Ok."""\n    return 1\n', encoding="utf-8")
            baseline = tmp_path / "base.json"

            buf = io.StringIO()
            with contextlib.redirect_stdout(buf):
                self.assertEqual(main(["analyze", str(proj), "--no-color", "--json", str(baseline)]), 0)
                self.assertEqual(main(["diff", str(baseline), str(proj), "--fail-on-regression"]), 0)

                (proj / "app.py").write_text(
                    '"""App."""\ndef ok(x):\n    if x:\n        if x > 1:\n            return 2\n    return 1\n',
                    encoding="utf-8",
                )
                self.assertEqual(main(["diff", str(baseline), str(proj), "--fail-on-regression"]), 1)

    def test_cli_loads_project_config_file(self) -> None:
        """CLI automatically applies `.codeatlas.toml` quality gates when present."""
        with tempfile.TemporaryDirectory() as tmp:
            proj = Path(tmp)
            (proj / ".codeatlas.toml").write_text("fail_on_cycles = true\n", encoding="utf-8")
            self._create_cyclic_project(proj)
            buf_out = io.StringIO()
            buf_err = io.StringIO()
            with contextlib.redirect_stdout(buf_out), contextlib.redirect_stderr(buf_err):
                code = main(["analyze", str(proj), "--no-color"])
            self.assertEqual(code, 1)
            self.assertIn("circular dependency", buf_err.getvalue())

    def test_html_escapes_closing_script_tag(self) -> None:
        """Embedded JSON escapes `</` sequences so reports cannot break script tags."""
        report = ProjectReport(root_path="/tmp/</script><img src=x>", project_name="evil</script>")
        rendered = render_html_report(report, live_mode=False)
        self.assertNotIn("evil</script>", rendered)
        self.assertIn("<\\/script>", rendered)

    def test_live_server_endpoints(self) -> None:
        """Live HTTP server responds with HTML UI on `/` and JSON payload on `/api/report`."""
        repo_root = Path(__file__).resolve().parents[1] / "src"
        server = create_server(repo_root, port=0)
        port = server.server_address[1]
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        try:
            with urllib.request.urlopen(f"http://127.0.0.1:{port}/", timeout=5) as resp:
                self.assertEqual(resp.status, 200)
                body = resp.read().decode("utf-8")
                self.assertIn("Re-analyze", body)
                self.assertIn("cc-hist-canvas", body)

            with urllib.request.urlopen(f"http://127.0.0.1:{port}/api/report", timeout=5) as resp:
                self.assertEqual(resp.status, 200)
                payload = json.loads(resp.read().decode("utf-8"))
                self.assertEqual(payload["summary"]["cycle_count"], 0)
                self.assertGreater(payload["summary"]["module_count"], 8)
        finally:
            server.shutdown()
            server.server_close()
            thread.join(timeout=2)


if __name__ == "__main__":
    unittest.main()
