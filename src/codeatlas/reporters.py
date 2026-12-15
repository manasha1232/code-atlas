"""Terminal, JSON, and CI quality-gate reporters for CodeAtlas."""

from __future__ import annotations

import json

from codeatlas.models import ProjectReport


def _ansi(text: str, code: str, enabled: bool) -> str:
    """Wrap text in an ANSI escape sequence when color output is enabled."""
    if not enabled:
        return text
    return f"\033[{code}m{text}\033[0m"


def _score_color(score: int) -> str:
    """Return ANSI color code corresponding to an architecture health score."""
    if score >= 85:
        return "32"
    if score >= 65:
        return "33"
    return "31"


def format_json_report(report: ProjectReport, *, indent: int = 2) -> str:
    """Serialize a `ProjectReport` into formatted JSON."""
    return json.dumps(report.to_dict(), indent=indent)


def evaluate_gates(
    report: ProjectReport,
    *,
    fail_on_cycles: bool = False,
    max_complexity: int | None = None,
    max_nesting: int | None = None,
    max_function_sloc: int | None = None,
    min_doc_coverage: float | None = None,
    min_maintainability: float | None = None,
) -> list[str]:
    """Check quality gates and return human-readable violation messages."""
    violations: list[str] = []
    if fail_on_cycles and report.cycles:
        violations.append(
            f"Found {len(report.cycles)} circular dependency group(s); expected 0."
        )
    if max_complexity is not None and report.max_complexity > max_complexity:
        violations.append(
            f"Max cyclomatic complexity is {report.max_complexity}, exceeding limit {max_complexity}."
        )
    if max_nesting is not None and report.max_nesting > max_nesting:
        violations.append(
            f"Max nesting depth is {report.max_nesting}, exceeding limit {max_nesting}."
        )
    if max_function_sloc is not None and report.max_function_sloc > max_function_sloc:
        violations.append(
            f"Max function SLOC is {report.max_function_sloc}, exceeding limit {max_function_sloc}."
        )
    if min_doc_coverage is not None and report.docstring_coverage < min_doc_coverage:
        violations.append(
            f"Docstring coverage is {report.docstring_coverage:.1f}%, below minimum {min_doc_coverage:.1f}%."
        )
    if min_maintainability is not None and report.avg_maintainability < min_maintainability:
        violations.append(
            f"Avg maintainability index is {report.avg_maintainability:.1f}, below minimum {min_maintainability:.1f}."
        )
    return violations


def format_terminal_report(
    report: ProjectReport,
    *,
    color: bool = True,
    top_n: int = 10,
) -> str:
    """Format a readable terminal summary of codebase metrics and hotspots."""
    lines: list[str] = []
    title = f"CodeAtlas Report: {report.project_name}"
    lines.append(_ansi(title, "1;36", color))
    lines.append("=" * len(title))

    score = report.health_score
    score_str = _ansi(f"{score}/100", f"1;{_score_color(score)}", color)
    lines.append(f"Root:                 {report.root_path}")
    lines.append(f"Health Score:         {score_str}")
    lines.append(f"Modules Analyzed:     {len(report.modules)}")
    lines.append(f"Lines (LOC / SLOC):   {report.total_loc} / {report.total_sloc}")
    lines.append(f"Functions/Methods:    {report.total_functions}")
    lines.append(f"Complexity (Avg/Max): {report.avg_complexity} / {report.max_complexity}")
    lines.append(f"Max Nesting / FnSLOC: {report.max_nesting} / {report.max_function_sloc}")
    lines.append(f"Avg Maintainability:  {report.avg_maintainability:.1f}/100")
    lines.append(f"Docstring Coverage:   {report.docstring_coverage:.1f}%")
    lines.append(f"Circular Deps:        {len(report.cycles)}")
    lines.append(f"Unused Candidates:    {len(report.unused_symbols)}")

    if report.cycles:
        lines.append("")
        lines.append(_ansi("Circular Dependencies", "1;31", color))
        lines.append("-" * 21)
        for idx, cycle in enumerate(report.cycles, start=1):
            chain = " -> ".join(cycle.example_path)
            lines.append(f"  {idx}. {chain}")

    hotspots = report.top_complex_functions(limit=max(1, top_n))
    if hotspots:
        lines.append("")
        lines.append(_ansi(f"Top Complexity Hotspots (max {top_n})", "1;33", color))
        lines.append("-" * 34)
        for fn in hotspots:
            lines.append(
                f"  CC={fn['cyclomatic_complexity']:<3} depth={fn['max_nesting']:<2} "
                f"sloc={fn['sloc']:<4} {fn['relative_path']}:{fn['lineno']} ({fn['qualified_name']})"
            )

    if report.unused_symbols:
        lines.append("")
        lines.append(_ansi("Unused Top-Level Symbol Candidates", "1;35", color))
        lines.append("-" * 34)
        for sym in report.unused_symbols[:top_n]:
            lines.append(
                f"  [{sym.kind}] {sym.relative_path}:{sym.lineno} -> {sym.symbol_name}"
            )
        remaining = len(report.unused_symbols) - top_n
        if remaining > 0:
            lines.append(f"  ... and {remaining} more")

    if report.skipped_files:
        lines.append("")
        lines.append(_ansi(f"Skipped Files ({len(report.skipped_files)})", "1;31", color))
        for skipped in report.skipped_files[:5]:
            lines.append(f"  {skipped.relative_path}: {skipped.reason}")

    return "\n".join(lines)
