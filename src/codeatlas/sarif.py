"""OASIS SARIF 2.1.0 exporter for GitHub Code Scanning integration."""

from __future__ import annotations

import json
from typing import Any

from codeatlas._version import __version__
from codeatlas.models import ProjectReport

SARIF_SCHEMA = (
    "https://raw.githubusercontent.com/oasis-tcs/sarif-spec/master/"
    "Schemata/sarif-schema-2.1.0.json"
)

_SARIF_RULES: list[dict[str, Any]] = [
    {
        "id": "CA001",
        "name": "CircularDependency",
        "shortDescription": {"text": "Circular import dependency detected"},
        "defaultConfiguration": {"level": "error"},
    },
    {
        "id": "CA002",
        "name": "HighCyclomaticComplexity",
        "shortDescription": {"text": "Function exceeds cyclomatic complexity threshold"},
        "defaultConfiguration": {"level": "warning"},
    },
    {
        "id": "CA003",
        "name": "DeepControlFlowNesting",
        "shortDescription": {"text": "Function exceeds recommended control-flow nesting depth"},
        "defaultConfiguration": {"level": "warning"},
    },
    {
        "id": "CA004",
        "name": "UnusedTopLevelSymbol",
        "shortDescription": {"text": "Top-level function or class has no detected references"},
        "defaultConfiguration": {"level": "note"},
    },
]


def _make_result(
    rule_id: str,
    level: str,
    message: str,
    uri: str,
    start_line: int = 1,
) -> dict[str, Any]:
    """Construct a single SARIF 2.1.0 result entry."""
    return {
        "ruleId": rule_id,
        "level": level,
        "message": {"text": message},
        "locations": [
            {
                "physicalLocation": {
                    "artifactLocation": {"uri": uri},
                    "region": {"startLine": max(1, start_line)},
                }
            }
        ],
    }


def _collect_sarif_results(
    report: ProjectReport,
    *,
    complexity_threshold: int = 10,
    nesting_threshold: int = 4,
) -> list[dict[str, Any]]:
    """Map cycles, complexity/nesting hotspots, and unused symbols to SARIF results."""
    results: list[dict[str, Any]] = []
    path_by_module = {mod.module_name: mod.relative_path for mod in report.modules}

    for cycle in report.cycles:
        first_mod = cycle.example_path[0] if cycle.example_path else cycle.modules[0]
        uri = path_by_module.get(first_mod, first_mod)
        chain = " -> ".join(cycle.example_path)
        results.append(
            _make_result("CA001", "error", f"Circular dependency cycle: {chain}", uri, 1)
        )

    for mod in report.modules:
        for fn in mod.functions:
            if fn.cyclomatic_complexity > complexity_threshold:
                results.append(
                    _make_result(
                        "CA002",
                        "warning",
                        f"Function '{fn.qualified_name}' has cyclomatic complexity "
                        f"{fn.cyclomatic_complexity} (threshold {complexity_threshold}).",
                        mod.relative_path,
                        fn.lineno,
                    )
                )
            if fn.max_nesting > nesting_threshold:
                results.append(
                    _make_result(
                        "CA003",
                        "warning",
                        f"Function '{fn.qualified_name}' has nesting depth "
                        f"{fn.max_nesting} (threshold {nesting_threshold}).",
                        mod.relative_path,
                        fn.lineno,
                    )
                )

    for sym in report.unused_symbols:
        results.append(
            _make_result(
                "CA004",
                "note",
                f"Top-level {sym.kind} '{sym.symbol_name}' appears unreferenced.",
                sym.relative_path,
                sym.lineno,
            )
        )

    return results


def build_sarif_dict(
    report: ProjectReport,
    *,
    complexity_threshold: int = 10,
    nesting_threshold: int = 4,
) -> dict[str, Any]:
    """Build a SARIF 2.1.0 compliant dictionary for `report`."""
    return {
        "$schema": SARIF_SCHEMA,
        "version": "2.1.0",
        "runs": [
            {
                "tool": {
                    "driver": {
                        "name": "CodeAtlas",
                        "version": __version__,
                        "informationUri": "https://github.com/manasha1232/code-atlas",
                        "rules": _SARIF_RULES,
                    }
                },
                "results": _collect_sarif_results(
                    report,
                    complexity_threshold=complexity_threshold,
                    nesting_threshold=nesting_threshold,
                ),
            }
        ],
    }


def format_sarif_report(
    report: ProjectReport,
    *,
    complexity_threshold: int = 10,
    nesting_threshold: int = 4,
    indent: int = 2,
) -> str:
    """Serialize `report` as a formatted SARIF 2.1.0 JSON string."""
    payload = build_sarif_dict(
        report,
        complexity_threshold=complexity_threshold,
        nesting_threshold=nesting_threshold,
    )
    return json.dumps(payload, indent=indent)
