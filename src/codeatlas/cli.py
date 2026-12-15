"""Command-line interface for CodeAtlas."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Sequence

from codeatlas._version import __version__
from codeatlas.analyzer import analyze_project
from codeatlas.badges import render_project_badge
from codeatlas.config import CodeAtlasConfig, load_config
from codeatlas.diffing import compare_reports, format_diff_terminal, load_baseline_dict
from codeatlas.exporters import (
    format_csv_report,
    format_markdown_report,
    format_mermaid_graph,
)
from codeatlas.models import ProjectReport
from codeatlas.reporters import (
    evaluate_gates,
    format_json_report,
    format_terminal_report,
)
from codeatlas.sarif import format_sarif_report
from codeatlas.web_ui import render_html_report, serve_report

_STARTER_TOML = """# CodeAtlas project configuration
exclude = ["build/*", "dist/*", ".venv/*"]
include_type_checking = false
use_cache = false
fail_on_cycles = true
max_complexity = 15
max_nesting = 5
min_doc_coverage = 90.0
min_maintainability = 20.0
top = 10
"""


def _add_shared_analysis_flags(cmd: argparse.ArgumentParser) -> None:
    """Attach common discovery and config flags to a subcommand parser."""
    cmd.add_argument("path", nargs="?", default=".", help="Project root directory (default: .)")
    cmd.add_argument("--config", metavar="FILE", help="Explicit TOML configuration file path")
    cmd.add_argument("--exclude", action="append", default=[], help="Glob pattern to exclude")
    cmd.add_argument(
        "--include-type-checking",
        action="store_true",
        default=None,
        help="Include `if TYPE_CHECKING:` imports in dependency graph",
    )
    cmd.add_argument(
        "--cache",
        action="store_true",
        default=None,
        help="Enable incremental file-hash analysis cache (.codeatlas_cache.json)",
    )


def _add_analyze_subparser(subparsers: argparse._SubParsersAction[argparse.ArgumentParser]) -> None:
    """Register the `analyze` subcommand."""
    cmd = subparsers.add_parser("analyze", help="Analyze a Python codebase and export reports.")
    _add_shared_analysis_flags(cmd)
    cmd.add_argument("--json", nargs="?", const="-", metavar="FILE", help="Write JSON report")
    cmd.add_argument("--html", metavar="FILE", help="Write interactive HTML dashboard to FILE")
    cmd.add_argument("--markdown", metavar="FILE", help="Write Markdown report to FILE")
    cmd.add_argument("--mermaid", metavar="FILE", help="Write Mermaid flowchart to FILE")
    cmd.add_argument("--csv", metavar="FILE", help="Write CSV module table to FILE")
    cmd.add_argument("--sarif", metavar="FILE", help="Write OASIS SARIF 2.1.0 JSON to FILE")
    cmd.add_argument("--badge", metavar="FILE", help="Write SVG health badge to FILE")
    cmd.add_argument("--top", type=int, default=None, help="Number of hotspots to show")
    cmd.add_argument("--no-color", action="store_true", help="Disable ANSI colors")
    cmd.add_argument("--fail-on-cycles", action="store_true", default=None, help="Exit 1 if cycles exist")
    cmd.add_argument("--max-complexity", type=int, default=None, help="Fail if max complexity exceeds N")
    cmd.add_argument("--max-nesting", type=int, default=None, help="Fail if max nesting exceeds N")
    cmd.add_argument("--max-fn-sloc", type=int, default=None, help="Fail if max function SLOC exceeds N")
    cmd.add_argument("--min-doc-coverage", type=float, default=None, help="Fail if docstring % < PCT")
    cmd.add_argument("--min-mi", type=float, default=None, help="Fail if avg Maintainability Index < MI")


def _build_parser() -> argparse.ArgumentParser:
    """Create the top-level `codeatlas` argument parser."""
    parser = argparse.ArgumentParser(
        prog="codeatlas",
        description="Zero-dependency Python AST complexity and dependency analyzer.",
    )
    parser.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    subparsers = parser.add_subparsers(dest="command", required=True)

    _add_analyze_subparser(subparsers)

    serve_cmd = subparsers.add_parser("serve", help="Launch interactive local CodeAtlas server.")
    _add_shared_analysis_flags(serve_cmd)
    serve_cmd.add_argument("--port", type=int, default=8765, help="Local HTTP port (default: 8765)")
    serve_cmd.add_argument("--no-open", action="store_true", help="Do not auto-open web browser")

    diff_cmd = subparsers.add_parser("diff", help="Compare current analysis against baseline JSON.")
    diff_cmd.add_argument("baseline", help="Path to baseline JSON report")
    _add_shared_analysis_flags(diff_cmd)
    diff_cmd.add_argument("--json", action="store_true", help="Print diff output as JSON")
    diff_cmd.add_argument(
        "--fail-on-regression",
        action="store_true",
        help="Exit 1 if new cycles, higher max complexity, or lower health score are detected",
    )

    badge_cmd = subparsers.add_parser("badge", help="Generate a standalone SVG status badge.")
    _add_shared_analysis_flags(badge_cmd)
    badge_cmd.add_argument(
        "--metric",
        choices=("health", "complexity", "docs", "cycles"),
        default="health",
        help="Metric to display on the SVG badge (default: health)",
    )
    badge_cmd.add_argument("--output", "-o", default="-", help="Output SVG file path (default: stdout)")

    init_cmd = subparsers.add_parser("init", help="Create a starter `.codeatlas.toml` file.")
    init_cmd.add_argument("path", nargs="?", default=".", help="Project root directory (default: .)")
    init_cmd.add_argument("--force", action="store_true", help="Overwrite existing `.codeatlas.toml`")

    return parser


def _write_text_file(path_str: str, content: str) -> None:
    """Write text content to a destination path, creating parent directories."""
    target = Path(path_str)
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(content, encoding="utf-8")


def _merge_config(args: argparse.Namespace) -> CodeAtlasConfig:
    """Load project TOML config and apply explicit CLI overrides."""
    cfg = load_config(args.path, config_path=args.config)
    return CodeAtlasConfig(
        exclude=tuple([*cfg.exclude, *args.exclude]),
        include_type_checking=(
            args.include_type_checking
            if args.include_type_checking is not None
            else cfg.include_type_checking
        ),
        use_cache=args.cache if args.cache is not None else cfg.use_cache,
        fail_on_cycles=(
            args.fail_on_cycles if getattr(args, "fail_on_cycles", None) is not None else cfg.fail_on_cycles
        ),
        max_complexity=(
            args.max_complexity if getattr(args, "max_complexity", None) is not None else cfg.max_complexity
        ),
        max_nesting=(
            args.max_nesting if getattr(args, "max_nesting", None) is not None else cfg.max_nesting
        ),
        max_function_sloc=(
            args.max_fn_sloc if getattr(args, "max_fn_sloc", None) is not None else cfg.max_function_sloc
        ),
        min_doc_coverage=(
            args.min_doc_coverage
            if getattr(args, "min_doc_coverage", None) is not None
            else cfg.min_doc_coverage
        ),
        min_maintainability=(
            args.min_mi if getattr(args, "min_mi", None) is not None else cfg.min_maintainability
        ),
        top=args.top if getattr(args, "top", None) is not None else cfg.top,
    )


def _export_files(report: ProjectReport, args: argparse.Namespace, top_n: int) -> None:
    """Write any requested HTML, Markdown, Mermaid, CSV, SARIF, SVG badge, or JSON files."""
    if args.html:
        _write_text_file(args.html, render_html_report(report, live_mode=False))
    if args.markdown:
        _write_text_file(args.markdown, format_markdown_report(report, top_n=top_n))
    if args.mermaid:
        _write_text_file(args.mermaid, format_mermaid_graph(report))
    if args.csv:
        _write_text_file(args.csv, format_csv_report(report))
    if args.sarif:
        _write_text_file(args.sarif, format_sarif_report(report))
    if args.badge:
        _write_text_file(args.badge, render_project_badge(report, metric="health"))
    if args.json and args.json != "-":
        _write_text_file(args.json, format_json_report(report))


def _run_analyze(args: argparse.Namespace) -> int:
    """Execute the `analyze` subcommand and return an exit status code."""
    cfg = _merge_config(args)
    report = analyze_project(
        args.path,
        exclude=cfg.exclude,
        include_type_checking=cfg.include_type_checking,
        use_cache=cfg.use_cache,
    )
    _export_files(report, args, cfg.top)

    if args.json == "-":
        print(format_json_report(report))
    else:
        use_color = not args.no_color and sys.stdout.isatty()
        print(format_terminal_report(report, color=use_color, top_n=cfg.top))

    violations = evaluate_gates(
        report,
        fail_on_cycles=cfg.fail_on_cycles,
        max_complexity=cfg.max_complexity,
        max_nesting=cfg.max_nesting,
        max_function_sloc=cfg.max_function_sloc,
        min_doc_coverage=cfg.min_doc_coverage,
        min_maintainability=cfg.min_maintainability,
    )
    for msg in violations:
        print(f"GATE FAILED: {msg}", file=sys.stderr)
    return 1 if violations else 0


def _run_diff(args: argparse.Namespace) -> int:
    """Execute the `diff` subcommand against a baseline JSON report."""
    cfg = _merge_config(args)
    baseline = load_baseline_dict(args.baseline)
    current = analyze_project(
        args.path,
        exclude=cfg.exclude,
        include_type_checking=cfg.include_type_checking,
        use_cache=cfg.use_cache,
    )
    diff = compare_reports(baseline, current)
    if args.json:
        print(json.dumps(diff.to_dict(), indent=2))
    else:
        print(format_diff_terminal(diff))
    return 1 if args.fail_on_regression and diff.has_regressions else 0


def _run_badge(args: argparse.Namespace) -> int:
    """Execute the `badge` subcommand and emit an SVG badge."""
    cfg = _merge_config(args)
    report = analyze_project(
        args.path,
        exclude=cfg.exclude,
        include_type_checking=cfg.include_type_checking,
        use_cache=cfg.use_cache,
    )
    svg = render_project_badge(report, metric=args.metric)
    if args.output == "-":
        print(svg, end="")
    else:
        _write_text_file(args.output, svg)
    return 0


def _run_init(args: argparse.Namespace) -> int:
    """Execute the `init` subcommand to create `.codeatlas.toml`."""
    target = Path(args.path).resolve() / ".codeatlas.toml"
    if target.exists() and not args.force:
        print(f"Error: {target} already exists (pass --force to overwrite).", file=sys.stderr)
        return 2
    target.write_text(_STARTER_TOML, encoding="utf-8")
    print(f"Created {target}")
    return 0


def main(argv: Sequence[str] | None = None) -> int:
    """Entry point for the `codeatlas` CLI."""
    parser = _build_parser()
    args = parser.parse_args(argv)
    try:
        if args.command == "analyze":
            return _run_analyze(args)
        if args.command == "diff":
            return _run_diff(args)
        if args.command == "badge":
            return _run_badge(args)
        if args.command == "init":
            return _run_init(args)
        if args.command == "serve":
            cfg = _merge_config(args)
            serve_report(
                args.path,
                port=args.port,
                open_browser=not args.no_open,
                exclude=cfg.exclude,
                include_type_checking=cfg.include_type_checking,
            )
            return 0
    except (FileNotFoundError, NotADirectoryError, ValueError, OSError) as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 2
    return 0
