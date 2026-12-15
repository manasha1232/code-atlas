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
    return violations


