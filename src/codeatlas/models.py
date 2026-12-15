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
class ClassMetric:
    """Cohesion and structural metrics for a Python class definition."""

    name: str
    lineno: int
    method_count: int
    public_method_count: int
    attribute_count: int
    lcom_components: int
    cohesion_score: float
    has_docstring: bool

    def to_dict(self) -> dict[str, Any]:
        """Serialize class metrics into a JSON-compatible dictionary."""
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
    classes: list[ClassMetric] = field(default_factory=list)
    internal_imports: list[str] = field(default_factory=list)
    external_imports: list[str] = field(default_factory=list)
    type_checking_imports: list[str] = field(default_factory=list)
    afferent_coupling: int = 0
    efferent_coupling: int = 0
    instability: float = 0.0
    maintainability_index: float = 100.0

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
            "maintainability_index": self.maintainability_index,
            "internal_imports": self.internal_imports,
            "external_imports": self.external_imports,
            "type_checking_imports": self.type_checking_imports,
            "functions": [fn.to_dict() for fn in self.functions],
            "classes": [cls.to_dict() for cls in self.classes],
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
class ProjectReport:
    """Complete analysis report for a Python codebase."""

    root_path: str
    project_name: str
    modules: list[ModuleReport] = field(default_factory=list)
    cycles: list[CycleReport] = field(default_factory=list)
    unused_symbols: list[UnusedSymbol] = field(default_factory=list)
    skipped_files: list[SkippedFile] = field(default_factory=list)

    @property
    def total_loc(self) -> int:
        """Return sum of physical lines across all analyzed modules."""
        return sum(mod.loc for mod in self.modules)

    @property
    def total_sloc(self) -> int:
        """Return sum of non-blank, non-comment lines across modules."""
        return sum(mod.sloc for mod in self.modules)

    @property
    def total_functions(self) -> int:
        """Return total count of analyzed functions and methods."""
        return sum(len(mod.functions) for mod in self.modules)

    @property
    def avg_complexity(self) -> float:
        """Return mean cyclomatic complexity across all analyzed functions."""
        all_fns = [fn for mod in self.modules for fn in mod.functions]
        if not all_fns:
            return 0.0
        return round(sum(fn.cyclomatic_complexity for fn in all_fns) / len(all_fns), 2)

    @property
    def max_complexity(self) -> int:
        """Return highest cyclomatic complexity in the project."""
        return max((mod.max_complexity for mod in self.modules), default=0)

    @property
    def max_nesting(self) -> int:
        """Return deepest control-flow nesting across all analyzed modules."""
        return max((mod.max_nesting for mod in self.modules), default=0)

    @property
    def max_function_sloc(self) -> int:
        """Return largest source-line count among analyzed functions."""
        return max(
            (fn.sloc for mod in self.modules for fn in mod.functions),
            default=0,
        )

    @property
    def avg_maintainability(self) -> float:
        """Return mean Maintainability Index across all analyzed modules."""
        if not self.modules:
            return 100.0
        return round(
            sum(mod.maintainability_index for mod in self.modules) / len(self.modules),
            1,
        )

    @property
    def docstring_coverage(self) -> float:
        """Return overall docstring coverage percentage across modules, classes, and functions."""
        documented = sum(mod.documented_symbols for mod in self.modules)
        total = sum(mod.total_documentable_symbols for mod in self.modules)
        if total == 0:
            return 100.0
        return round((documented / total) * 100.0, 1)

    @property
    def health_score(self) -> int:
        """Compute a deterministic 0-100 architecture health score."""
        if not self.modules:
            return 100
        score = 100.0
        score -= len(self.cycles) * 12.0
        if self.avg_complexity > 5.0:
            score -= min(25.0, (self.avg_complexity - 5.0) * 3.5)
        if self.max_complexity > 15:
            score -= min(20.0, (self.max_complexity - 15) * 1.5)
        missing_doc_ratio = max(0.0, (100.0 - self.docstring_coverage) / 100.0)
        score -= missing_doc_ratio * 20.0
        unused_ratio = len(self.unused_symbols) / max(1, self.total_functions)
        score -= min(10.0, unused_ratio * 30.0)
        return max(0, min(100, round(score)))

    def top_complex_functions(self, limit: int = 15) -> list[dict[str, Any]]:
        """Return the highest-complexity functions annotated with module metadata."""
        entries: list[dict[str, Any]] = []
        for mod in self.modules:
            for fn in mod.functions:
                entries.append(
                    {
                        "module_name": mod.module_name,
                        "relative_path": mod.relative_path,
                        **fn.to_dict(),
                    }
                )
        entries.sort(
            key=lambda item: (
                -item["cyclomatic_complexity"],
                -item["max_nesting"],
                -item["sloc"],
                item["module_name"],
                item["lineno"],
            )
        )
        return entries[:limit]

    def to_dict(self) -> dict[str, Any]:
        """Serialize the complete project report to a dictionary."""
        external_counts: dict[str, int] = {}
        for mod in self.modules:
            for ext in mod.external_imports:
                external_counts[ext] = external_counts.get(ext, 0) + 1
        top_externals = [
            {"package": name, "dependents": count}
            for name, count in sorted(external_counts.items(), key=lambda kv: (-kv[1], kv[0]))
        ]
        return {
            "project_name": self.project_name,
            "root_path": self.root_path,
            "summary": {
                "module_count": len(self.modules),
                "total_loc": self.total_loc,
                "total_sloc": self.total_sloc,
                "total_functions": self.total_functions,
                "avg_complexity": self.avg_complexity,
                "max_complexity": self.max_complexity,
                "max_nesting": self.max_nesting,
                "max_function_sloc": self.max_function_sloc,
                "avg_maintainability": self.avg_maintainability,
                "cycle_count": len(self.cycles),
                "unused_symbol_count": len(self.unused_symbols),
                "docstring_coverage": self.docstring_coverage,
                "health_score": self.health_score,
                "skipped_file_count": len(self.skipped_files),
            },
            "cycles": [cycle.to_dict() for cycle in self.cycles],
            "modules": [mod.to_dict() for mod in self.modules],
            "top_complex_functions": self.top_complex_functions(25),
            "unused_symbols": [sym.to_dict() for sym in self.unused_symbols],
            "external_dependencies": top_externals,
            "skipped_files": [item.to_dict() for item in self.skipped_files],
        }
