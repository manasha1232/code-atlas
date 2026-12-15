"""Directory discovery and orchestration for full-project analysis."""

from __future__ import annotations

import ast
from fnmatch import fnmatch
from pathlib import Path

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


