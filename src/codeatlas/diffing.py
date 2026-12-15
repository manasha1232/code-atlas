"""Baseline comparison and architecture regression detection."""

from __future__ import annotations

import json
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any

from codeatlas.models import ProjectReport


@dataclass(frozen=True, slots=True)
class ModuleDelta:
    """Metric deltas for a module present in both baseline and current reports."""

    module_name: str
    sloc_delta: int
    max_complexity_before: int
    max_complexity_after: int
    complexity_delta: int
    instability_delta: float

    def to_dict(self) -> dict[str, Any]:
        """Serialize module delta into a JSON-compatible dictionary."""
        return asdict(self)


@dataclass(slots=True)
class DiffReport:
    """Comparison summary between a baseline report and the current analysis."""

    project_name: str
    health_delta: int
    sloc_delta: int
    avg_complexity_delta: float
    max_complexity_delta: int
    doc_coverage_delta: float
    maintainability_delta: float
    cycle_delta: int
    added_cycles: list[list[str]] = field(default_factory=list)
    resolved_cycles: list[list[str]] = field(default_factory=list)
    added_modules: list[str] = field(default_factory=list)
    removed_modules: list[str] = field(default_factory=list)
    module_deltas: list[ModuleDelta] = field(default_factory=list)

    @property
    def has_regressions(self) -> bool:
        """Return True if circular dependencies grew, max complexity rose, or health fell."""
        return bool(
            self.added_cycles
            or self.cycle_delta > 0
            or self.max_complexity_delta > 0
            or self.health_delta < 0
        )

    def to_dict(self) -> dict[str, Any]:
        """Serialize diff report into a JSON-compatible dictionary."""
        return {
            "project_name": self.project_name,
            "health_delta": self.health_delta,
            "sloc_delta": self.sloc_delta,
            "avg_complexity_delta": self.avg_complexity_delta,
            "max_complexity_delta": self.max_complexity_delta,
            "doc_coverage_delta": self.doc_coverage_delta,
            "maintainability_delta": self.maintainability_delta,
            "cycle_delta": self.cycle_delta,
            "has_regressions": self.has_regressions,
            "added_cycles": self.added_cycles,
            "resolved_cycles": self.resolved_cycles,
            "added_modules": self.added_modules,
            "removed_modules": self.removed_modules,
            "module_deltas": [item.to_dict() for item in self.module_deltas],
        }


def load_baseline_dict(path: str | Path) -> dict[str, Any]:
    """Load a previously exported JSON report file from disk."""
    baseline_path = Path(path)
    if not baseline_path.is_file():
        raise FileNotFoundError(f"Baseline file not found: {baseline_path}")
    raw = json.loads(baseline_path.read_text(encoding="utf-8"))
    if not isinstance(raw, dict) or "summary" not in raw or "modules" not in raw:
        raise ValueError(f"Invalid CodeAtlas JSON report format: {baseline_path}")
    return raw


def _cycle_signatures(raw: dict[str, Any]) -> dict[tuple[str, ...], list[str]]:
    """Map sorted cycle module tuples to their representative paths."""
    result: dict[tuple[str, ...], list[str]] = {}
    for entry in raw.get("cycles", []):
        mods = sorted(entry.get("modules", []))
        if mods:
            result[tuple(mods)] = list(entry.get("example_path", mods))
    return result


def compare_reports(
    baseline: dict[str, Any] | ProjectReport,
    current: ProjectReport,
) -> DiffReport:
    """Compare a baseline report against the current `ProjectReport`."""
    base_dict = baseline.to_dict() if isinstance(baseline, ProjectReport) else baseline
    curr_dict = current.to_dict()

    base_sum = base_dict["summary"]
    curr_sum = curr_dict["summary"]

    base_mods = {m["module_name"]: m for m in base_dict.get("modules", [])}
    curr_mods = {m["module_name"]: m for m in curr_dict.get("modules", [])}

    added_modules = sorted(set(curr_mods) - set(base_mods))
    removed_modules = sorted(set(base_mods) - set(curr_mods))
    common_modules = sorted(set(base_mods) & set(curr_mods))

    deltas: list[ModuleDelta] = []
    for name in common_modules:
        bm = base_mods[name]
        cm = curr_mods[name]
        sloc_d = cm["sloc"] - bm["sloc"]
        cc_d = cm["max_complexity"] - bm["max_complexity"]
        inst_d = round(cm["instability"] - bm["instability"], 3)
        if sloc_d != 0 or cc_d != 0 or inst_d != 0.0:
            deltas.append(
                ModuleDelta(
                    module_name=name,
                    sloc_delta=sloc_d,
                    max_complexity_before=bm["max_complexity"],
                    max_complexity_after=cm["max_complexity"],
                    complexity_delta=cc_d,
                    instability_delta=inst_d,
                )
            )
    deltas.sort(key=lambda d: (-d.complexity_delta, -abs(d.sloc_delta), d.module_name))

    base_cycles = _cycle_signatures(base_dict)
    curr_cycles = _cycle_signatures(curr_dict)
    added_cycles = [curr_cycles[k] for k in sorted(set(curr_cycles) - set(base_cycles))]
    resolved_cycles = [base_cycles[k] for k in sorted(set(base_cycles) - set(curr_cycles))]

    base_mi = float(base_sum.get("avg_maintainability", 100.0))
    curr_mi = float(curr_sum.get("avg_maintainability", 100.0))

    return DiffReport(
        project_name=current.project_name,
        health_delta=curr_sum["health_score"] - base_sum["health_score"],
        sloc_delta=curr_sum["total_sloc"] - base_sum["total_sloc"],
        avg_complexity_delta=round(curr_sum["avg_complexity"] - base_sum["avg_complexity"], 2),
        max_complexity_delta=curr_sum["max_complexity"] - base_sum["max_complexity"],
        doc_coverage_delta=round(
            curr_sum["docstring_coverage"] - base_sum["docstring_coverage"], 1
        ),
        maintainability_delta=round(curr_mi - base_mi, 1),
        cycle_delta=curr_sum["cycle_count"] - base_sum["cycle_count"],
        added_cycles=added_cycles,
        resolved_cycles=resolved_cycles,
        added_modules=added_modules,
        removed_modules=removed_modules,
        module_deltas=deltas,
    )


def _signed(val: int | float) -> str:
    """Format a signed numeric delta."""
    return f"+{val}" if val > 0 else str(val)


def format_diff_terminal(diff: DiffReport) -> str:
    """Render a human-readable summary of baseline metric changes."""
    lines = [
        f"CodeAtlas Diff: {diff.project_name}",
        "=" * (16 + len(diff.project_name)),
        f"Health Score Delta:    {_signed(diff.health_delta)}",
        f"SLOC Delta:            {_signed(diff.sloc_delta)}",
        f"Avg Complexity Delta:  {_signed(diff.avg_complexity_delta)}",
        f"Max Complexity Delta:  {_signed(diff.max_complexity_delta)}",
        f"Maintainability Delta: {_signed(diff.maintainability_delta)}",
        f"Doc Coverage Delta:    {_signed(diff.doc_coverage_delta)}%",
        f"Cycle Count Delta:     {_signed(diff.cycle_delta)}",
        f"Regressions Detected:  {'Yes' if diff.has_regressions else 'No'}",
    ]
    if diff.added_cycles:
        lines.append("\nAdded Circular Dependencies:")
        for path in diff.added_cycles:
            lines.append(f"  + {' -> '.join(path)}")
    if diff.resolved_cycles:
        lines.append("\nResolved Circular Dependencies:")
        for path in diff.resolved_cycles:
            lines.append(f"  - {' -> '.join(path)}")
    if diff.module_deltas:
        lines.append("\nChanged Modules:")
        for item in diff.module_deltas[:15]:
            lines.append(
                f"  {item.module_name}: SLOC {_signed(item.sloc_delta)}, "
                f"MaxCC {item.max_complexity_before}->{item.max_complexity_after} ({_signed(item.complexity_delta)})"
            )
    return "\n".join(lines)
