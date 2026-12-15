"""Directory discovery and orchestration for full-project analysis."""

from __future__ import annotations

import ast
from fnmatch import fnmatch
from pathlib import Path
from typing import Any

from codeatlas.cache import CACHE_FILENAME, AnalysisCache
from codeatlas.cohesion import collect_class_metrics, compute_maintainability_index
from codeatlas.complexity import collect_module_metrics
from codeatlas.graph import compute_coupling_metrics, find_cycles, find_unused_symbols
from codeatlas.imports import extract_import_edges
from codeatlas.models import ModuleReport, ProjectReport, SkippedFile

DEFAULT_EXCLUDE_DIRS: frozenset[str] = frozenset(
    {
        ".git",
        ".hg",
        ".svn",
        "__pycache__",
        ".venv",
        "venv",
        "env",
        ".env",
        "node_modules",
        ".mypy_cache",
        ".pytest_cache",
        ".ruff_cache",
        ".tox",
        "dist",
        "build",
    }
)


def _is_excluded(rel_path: Path, exclude_patterns: tuple[str, ...]) -> bool:
    """Return True if a relative path matches built-in ignore dirs or user globs."""
    parts = rel_path.parts
    for part in parts[:-1]:
        if part in DEFAULT_EXCLUDE_DIRS or part.endswith(".egg-info"):
            return True
    posix = rel_path.as_posix()
    return any(fnmatch(posix, pattern) or fnmatch(rel_path.name, pattern) for pattern in exclude_patterns)


def _derive_module_name(rel_path: Path, has_src_layout: bool) -> tuple[str, bool]:
    """Convert a relative `.py` path into a dotted module name and package flag."""
    parts = list(rel_path.with_suffix("").parts)
    if has_src_layout and len(parts) >= 2 and parts[0] == "src":
        parts = parts[1:]
    is_package = len(parts) > 0 and parts[-1] == "__init__"
    if is_package:
        parts = parts[:-1]
    module_name = ".".join(parts) if parts else "__root__"
    return module_name, is_package


def _discover_python_files(root: Path, exclude_patterns: tuple[str, ...]) -> list[Path]:
    """Discover `.py` files under `root` in deterministic sorted order."""
    discovered: list[Path] = []
    for path in sorted(root.rglob("*.py")):
        if not path.is_file():
            continue
        rel = path.relative_to(root)
        if not _is_excluded(rel, exclude_patterns):
            discovered.append(path)
    return discovered


def _compute_or_load_metrics(
    *,
    file_path: Path,
    rel_posix: str,
    source: str,
    tree: ast.Module,
    cache: AnalysisCache | None,
) -> dict[str, Any]:
    """Retrieve cached module metrics when valid or compute them freshly from AST."""
    stat = file_path.stat()
    if cache is not None:
        cached = cache.lookup(
            rel_posix,
            mtime_ns=stat.st_mtime_ns,
            size=stat.st_size,
            source=source,
        )
        if cached is not None:
            return cached

    metrics = collect_module_metrics(source, tree)
    classes = collect_class_metrics(tree)
    total_cc = sum(fn.cyclomatic_complexity for fn in metrics["functions"])  # type: ignore[arg-type]
    mi = compute_maintainability_index(source, metrics["sloc"], total_cc)  # type: ignore[arg-type]

    if cache is not None:
        cache.store(
            rel_posix,
            mtime_ns=stat.st_mtime_ns,
            size=stat.st_size,
            source=source,
            metrics=metrics,
            maintainability_index=mi,
            classes=classes,
        )
    return {
        **metrics,
        "classes": classes,
        "maintainability_index": mi,
    }


def _classify_edges(
    edges: list[Any],
    module_name: str,
    include_type_checking: bool,
) -> tuple[list[str], list[str], list[str]]:
    """Split module import edges into runtime internal, type-checking, and external lists."""
    internal_runtime: list[str] = []
    type_checking_internal: list[str] = []
    external_pkgs: list[str] = []

    for edge in edges:
        if edge.is_internal:
            if edge.is_type_checking:
                type_checking_internal.append(edge.target)
                if include_type_checking:
                    internal_runtime.append(edge.target)
            else:
                internal_runtime.append(edge.target)
        else:
            external_pkgs.append(edge.target)

    return (
        sorted(set(internal_runtime) - {module_name}),
        sorted(set(type_checking_internal) - {module_name}),
        sorted(set(external_pkgs)),
    )


def analyze_project(
    root: str | Path,
    *,
    exclude: tuple[str, ...] | list[str] = (),
    include_type_checking: bool = False,
    use_cache: bool = False,
    cache_path: str | Path | None = None,
) -> ProjectReport:
    """Analyze all Python modules under `root` and return a complete `ProjectReport`."""
    root_path = Path(root).resolve()
    if not root_path.exists():
        raise FileNotFoundError(f"Target path does not exist: {root_path}")
    if not root_path.is_dir():
        raise NotADirectoryError(f"Target path is not a directory: {root_path}")

    exclude_patterns = tuple(exclude)
    src_dir = root_path / "src"
    has_src_layout = src_dir.is_dir() and not (src_dir / "__init__.py").exists()

    resolved_cache_path = Path(cache_path) if cache_path else root_path / CACHE_FILENAME
    cache = AnalysisCache.load(resolved_cache_path) if use_cache else None

    files = _discover_python_files(root_path, exclude_patterns)
    report = ProjectReport(root_path=str(root_path), project_name=root_path.name)

    parsed_entries: list[tuple[Path, str, str, bool, str, ast.Module]] = []
    for file_path in files:
        rel_path = file_path.relative_to(root_path)
        rel_posix = rel_path.as_posix()
        try:
            source = file_path.read_text(encoding="utf-8")
            tree = ast.parse(source, filename=rel_posix)
        except (OSError, UnicodeDecodeError, SyntaxError) as exc:
            report.skipped_files.append(SkippedFile(relative_path=rel_posix, reason=str(exc)))
            continue

        module_name, is_package = _derive_module_name(rel_path, has_src_layout)
        parsed_entries.append((file_path, module_name, rel_posix, is_package, source, tree))

    known_modules = {entry[1] for entry in parsed_entries}
    adjacency: dict[str, set[str]] = {entry[1]: set() for entry in parsed_entries}
    parsed_for_unused: list[tuple[ModuleReport, ast.Module]] = []

    for file_path, module_name, rel_posix, is_package, source, tree in parsed_entries:
        metrics = _compute_or_load_metrics(
            file_path=file_path,
            rel_posix=rel_posix,
            source=source,
            tree=tree,
            cache=cache,
        )
        edges = extract_import_edges(tree, module_name, is_package, known_modules)
        dedup_internal, dedup_type_checking, dedup_external = _classify_edges(
            edges, module_name, include_type_checking
        )
        adjacency[module_name].update(dedup_internal)

        mod_report = ModuleReport(
            module_name=module_name,
            relative_path=rel_posix,
            loc=metrics["loc"],
            sloc=metrics["sloc"],
            has_module_docstring=metrics["has_module_docstring"],
            class_count=metrics["class_count"],
            documented_symbols=metrics["documented_symbols"],
            total_documentable_symbols=metrics["total_documentable_symbols"],
            functions=metrics["functions"],
            classes=metrics["classes"],
            internal_imports=dedup_internal,
            external_imports=dedup_external,
            type_checking_imports=dedup_type_checking,
            maintainability_index=metrics["maintainability_index"],
        )
        report.modules.append(mod_report)
        parsed_for_unused.append((mod_report, tree))

    if cache is not None:
        cache.save()

    report.modules.sort(key=lambda m: m.module_name)
    compute_coupling_metrics(report.modules, adjacency)
    report.cycles = find_cycles(adjacency)
    report.unused_symbols = find_unused_symbols(parsed_for_unused)
    return report
