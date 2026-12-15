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
class ModuleReport:
    """Aggregated structural and complexity metrics for a single Python module."""

    module_name: str
    relative_path: str
    loc: int
    sloc: int
    has_module_docstring: bool
    class_count: int
    documented_symbols: int
    total_documentable_symbols: int
    functions: list[FunctionMetric] = field(default_factory=list)
    internal_imports: list[str] = field(default_factory=list)
    external_imports: list[str] = field(default_factory=list)
    type_checking_imports: list[str] = field(default_factory=list)
    afferent_coupling: int = 0
    efferent_coupling: int = 0
    instability: float = 0.0

    @property
    def max_complexity(self) -> int:
        """Return highest cyclomatic complexity among module functions."""
        return max((fn.cyclomatic_complexity for fn in self.functions), default=0)

    @property
    def avg_complexity(self) -> float:
        """Return mean cyclomatic complexity across module functions."""
        if not self.functions:
            return 0.0
        total = sum(fn.cyclomatic_complexity for fn in self.functions)
        return round(total / len(self.functions), 2)

    @property
    def max_nesting(self) -> int:
        """Return deepest control-flow nesting across module functions."""
        return max((fn.max_nesting for fn in self.functions), default=0)

    @property
    def docstring_coverage(self) -> float:
        """Return percentage of documentable symbols with docstrings."""
        if self.total_documentable_symbols == 0:
            return 100.0
        pct = (self.documented_symbols / self.total_documentable_symbols) * 100.0
        return round(pct, 1)

    def to_dict(self) -> dict[str, Any]:
        """Serialize module report into a JSON-compatible dictionary."""
        return {
            "module_name": self.module_name,
            "relative_path": self.relative_path,
            "loc": self.loc,
            "sloc": self.sloc,
            "has_module_docstring": self.has_module_docstring,
            "class_count": self.class_count,
            "documented_symbols": self.documented_symbols,
            "total_documentable_symbols": self.total_documentable_symbols,
            "docstring_coverage": self.docstring_coverage,
            "function_count": len(self.functions),
            "max_complexity": self.max_complexity,
            "avg_complexity": self.avg_complexity,
            "max_nesting": self.max_nesting,
            "afferent_coupling": self.afferent_coupling,
            "efferent_coupling": self.efferent_coupling,
            "instability": self.instability,
            "internal_imports": self.internal_imports,
            "external_imports": self.external_imports,
            "type_checking_imports": self.type_checking_imports,
            "functions": [fn.to_dict() for fn in self.functions],
        }


@dataclass(frozen=True, slots=True)
class CycleReport:
    """Represents a strongly connected component forming a circular dependency."""

    modules: list[str]
    example_path: list[str]

    def to_dict(self) -> dict[str, Any]:
        """Serialize cycle report into a JSON-compatible dictionary."""
        return {"modules": self.modules, "example_path": self.example_path}


@dataclass(frozen=True, slots=True)
class UnusedSymbol:
    """Candidate unreferenced top-level function or class."""

    module_name: str
    relative_path: str
    symbol_name: str
    kind: str
    lineno: int

    def to_dict(self) -> dict[str, Any]:
        """Serialize unused symbol into a JSON-compatible dictionary."""
        return asdict(self)


@dataclass(frozen=True, slots=True)
class SkippedFile:
    """Represents a source file skipped due to parse or encoding failure."""

    relative_path: str
    reason: str

    def to_dict(self) -> dict[str, Any]:
        """Serialize skipped file info into a JSON-compatible dictionary."""
        return asdict(self)


@dataclass(slots=True)
