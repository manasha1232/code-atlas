"""Additional report exporters: Markdown, Mermaid dependency graphs, and CSV."""

from __future__ import annotations

import csv
import io
import re

from codeatlas.models import ProjectReport


def _mermaid_node_id(module_name: str) -> str:
    """Convert a dotted module name into a valid Mermaid node identifier."""
    sanitized = re.sub(r"[^A-Za-z0-9_]", "_", module_name)
    return f"m_{sanitized}"


def format_mermaid_graph(report: ProjectReport) -> str:
    """Render internal module dependencies as a Mermaid flowchart."""
    cycle_edges: set[tuple[str, str]] = set()
    for cycle in report.cycles:
        members = set(cycle.modules)
        for mod in report.modules:
            if mod.module_name in members:
                for dst in mod.internal_imports:
                    if dst in members:
                        cycle_edges.add((mod.module_name, dst))

    lines: list[str] = ["flowchart LR"]
    for mod in report.modules:
        node_id = _mermaid_node_id(mod.module_name)
        label = f"{mod.module_name} (CC:{mod.max_complexity})"
        lines.append(f'    {node_id}["{label}"]')

    edge_idx = 0
    cyclic_indices: list[int] = []
    for mod in report.modules:
        src_id = _mermaid_node_id(mod.module_name)
        for dst in mod.internal_imports:
            dst_id = _mermaid_node_id(dst)
            is_cyclic = (mod.module_name, dst) in cycle_edges
            arrow = "-.->" if is_cyclic else "-->"
            lines.append(f"    {src_id} {arrow} {dst_id}")
            if is_cyclic:
                cyclic_indices.append(edge_idx)
            edge_idx += 1

    for idx in cyclic_indices:
        lines.append(f"    linkStyle {idx} stroke:#fb7185,stroke-width:2px")
    return "\n".join(lines)


def format_markdown_report(report: ProjectReport, *, top_n: int = 10) -> str:
    """Render a GitHub-flavored Markdown summary suitable for PRs and docs."""
    lines: list[str] = [
        f"# CodeAtlas Report: `{report.project_name}`",
        "",
        "| Metric | Value |",
        "| --- | ---: |",
        f"| Health Score | **{report.health_score}/100** |",
        f"| Modules | {len(report.modules)} |",
        f"| SLOC / LOC | {report.total_sloc} / {report.total_loc} |",
        f"| Functions | {report.total_functions} |",
        f"| Complexity (Avg / Max) | {report.avg_complexity} / {report.max_complexity} |",
        f"| Max Nesting | {report.max_nesting} |",
        f"| Docstring Coverage | {report.docstring_coverage:.1f}% |",
        f"| Circular Dependencies | {len(report.cycles)} |",
        f"| Unused Candidates | {len(report.unused_symbols)} |",
    ]

    if report.cycles:
        lines.extend(["", "## Circular Dependencies", ""])
        for idx, cycle in enumerate(report.cycles, start=1):
            chain = " -> ".join(f"`{m}`" for m in cycle.example_path)
            lines.append(f"{idx}. {chain}")

    hotspots = report.top_complex_functions(limit=max(1, top_n))
    if hotspots:
        lines.extend(
            [
                "",
                f"## Top Complexity Hotspots (Top {len(hotspots)})",
                "",
                "| Function | Location | CC | Nesting | SLOC | Docstring |",
                "| --- | --- | ---: | ---: | ---: | :---: |",
            ]
        )
        for fn in hotspots:
            doc_mark = "Yes" if fn["has_docstring"] else "No"
            lines.append(
                f"| `{fn['qualified_name']}` | `{fn['relative_path']}:{fn['lineno']}` | "
                f"{fn['cyclomatic_complexity']} | {fn['max_nesting']} | {fn['sloc']} | {doc_mark} |"
            )

    if report.modules:
        lines.extend(
            [
                "",
                "## Module Dependency Graph",
                "",
                "```mermaid",
                format_mermaid_graph(report),
                "```",
            ]
        )

    return "\n".join(lines)


