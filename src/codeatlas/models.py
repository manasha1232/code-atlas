"""Data models for CodeAtlas static analysis reports."""

from __future__ import annotations

from dataclasses import asdict, dataclass, field
from typing import Any


@dataclass(frozen=True, slots=True)
class FunctionMetric:
    """Complexity and size metrics for a single function or method."""

    name: str
    qualified_name: str
    lineno: int
    end_lineno: int
    loc: int
    sloc: int
    cyclomatic_complexity: int
    max_nesting: int
    arg_count: int
    has_docstring: bool
    is_async: bool = False

    def to_dict(self) -> dict[str, Any]:
        """Serialize metrics into a JSON-compatible dictionary."""
        return asdict(self)


@dataclass(frozen=True, slots=True)
class ImportEdge:
    """Represents a resolved import statement from a source module."""

    target: str
    is_internal: bool
    is_relative: bool
    is_type_checking: bool
    lineno: int
    names: tuple[str, ...] = ()

    def to_dict(self) -> dict[str, Any]:
        """Serialize import edge into a JSON-compatible dictionary."""
        data = asdict(self)
        data["names"] = list(self.names)
        return data


@dataclass(slots=True)
