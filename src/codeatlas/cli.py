"""Command-line interface for CodeAtlas."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path
from typing import Sequence

from codeatlas.analyzer import analyze_project
from codeatlas.reporters import evaluate_gates, format_json_report, format_terminal_report
from codeatlas.web_ui import render_html_report, serve_report


def _build_parser() -> argparse.ArgumentParser:
    """Create the top-level `codeatlas` argument parser."""
    parser = argparse.ArgumentParser(
        prog="codeatlas",
        description="Zero-dependency Python AST complexity and dependency analyzer.",
    )
    subparsers = parser.add_subparsers(dest="command", required=True)

    analyze_cmd = subparsers.add_parser("analyze", help="Analyze a Python codebase.")
    analyze_cmd.add_argument("path", nargs="?", default=".", help="Project root directory")
    analyze_cmd.add_argument("--exclude", action="append", default=[], help="Glob pattern to exclude")
    analyze_cmd.add_argument("--include-type-checking", action="store_true")
    analyze_cmd.add_argument("--json", nargs="?", const="-", metavar="FILE")
    analyze_cmd.add_argument("--html", metavar="FILE")
    analyze_cmd.add_argument("--top", type=int, default=10)
    analyze_cmd.add_argument("--no-color", action="store_true")
    analyze_cmd.add_argument("--fail-on-cycles", action="store_true")
    analyze_cmd.add_argument("--max-complexity", type=int, default=None)
    analyze_cmd.add_argument("--min-doc-coverage", type=float, default=None)

    serve_cmd = subparsers.add_parser("serve", help="Launch live CodeAtlas dashboard.")
    serve_cmd.add_argument("path", nargs="?", default=".")
    serve_cmd.add_argument("--port", type=int, default=8765)
    serve_cmd.add_argument("--no-open", action="store_true")
    serve_cmd.add_argument("--exclude", action="append", default=[])
    serve_cmd.add_argument("--include-type-checking", action="store_true")
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    """Entry point for the `codeatlas` CLI."""
    args = _build_parser().parse_args(argv)
    try:
        if args.command == "serve":
            serve_report(
                args.path,
                port=args.port,
                open_browser=not args.no_open,
                exclude=tuple(args.exclude),
                include_type_checking=args.include_type_checking,
            )
            return 0
        report = analyze_project(
            args.path,
            exclude=tuple(args.exclude),
            include_type_checking=args.include_type_checking,
        )
        if args.html:
            Path(args.html).write_text(render_html_report(report), encoding="utf-8")
        if args.json == "-":
            print(format_json_report(report))
        else:
            if args.json:
                Path(args.json).write_text(format_json_report(report), encoding="utf-8")
            print(format_terminal_report(report, color=(not args.no_color and sys.stdout.isatty()), top_n=args.top))
        violations = evaluate_gates(
            report,
            fail_on_cycles=args.fail_on_cycles,
            max_complexity=args.max_complexity,
            min_doc_coverage=args.min_doc_coverage,
        )
        for msg in violations:
            print(f"GATE FAILED: {msg}", file=sys.stderr)
        return 1 if violations else 0
    except (FileNotFoundError, NotADirectoryError, OSError) as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 2