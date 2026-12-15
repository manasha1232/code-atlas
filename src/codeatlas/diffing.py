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


