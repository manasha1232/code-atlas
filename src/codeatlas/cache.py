"""Incremental file-level analysis cache keyed by relative path, size, mtime, and SHA256."""

from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from codeatlas.models import ClassMetric, FunctionMetric

CACHE_FILENAME = ".codeatlas_cache.json"
CACHE_VERSION = 1


def _hash_text(source: str) -> str:
    """Compute SHA256 hex digest for UTF-8 source text."""
    return hashlib.sha256(source.encode("utf-8")).hexdigest()


def _serialize_cached_entry(
    *,
    mtime_ns: int,
    size: int,
    sha256: str,
    metrics: dict[str, Any],
    maintainability_index: float,
    classes: list[ClassMetric],
) -> dict[str, Any]:
    """Build a JSON-serializable cache entry for a parsed Python module."""
    return {
        "mtime_ns": mtime_ns,
        "size": size,
        "sha256": sha256,
        "loc": metrics["loc"],
        "sloc": metrics["sloc"],
        "has_module_docstring": metrics["has_module_docstring"],
        "class_count": metrics["class_count"],
        "documented_symbols": metrics["documented_symbols"],
        "total_documentable_symbols": metrics["total_documentable_symbols"],
        "maintainability_index": maintainability_index,
        "functions": [fn.to_dict() for fn in metrics["functions"]],
        "classes": [cls.to_dict() for cls in classes],
    }


def _deserialize_metrics(entry: dict[str, Any]) -> dict[str, Any]:
    """Restore typed `FunctionMetric` and `ClassMetric` objects from cache JSON."""
    functions = [FunctionMetric(**item) for item in entry.get("functions", [])]
    classes = [ClassMetric(**item) for item in entry.get("classes", [])]
    return {
        "loc": int(entry["loc"]),
        "sloc": int(entry["sloc"]),
        "has_module_docstring": bool(entry["has_module_docstring"]),
        "class_count": int(entry["class_count"]),
        "documented_symbols": int(entry["documented_symbols"]),
        "total_documentable_symbols": int(entry["total_documentable_symbols"]),
        "maintainability_index": float(entry["maintainability_index"]),
        "functions": functions,
        "classes": classes,
    }


