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


