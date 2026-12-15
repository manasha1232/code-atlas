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


@dataclass(slots=True)
class AnalysisCache:
    """JSON-backed per-file metrics cache for incremental project analysis."""

    cache_path: Path
    entries: dict[str, dict[str, Any]] = field(default_factory=dict)
    hits: int = 0
    misses: int = 0

    @classmethod
    def load(cls, cache_path: Path) -> "AnalysisCache":
        """Load an existing cache file or initialize an empty cache on miss/corruption."""
        if not cache_path.is_file():
            return cls(cache_path=cache_path)
        try:
            raw = json.loads(cache_path.read_text(encoding="utf-8"))
            if not isinstance(raw, dict) or raw.get("version") != CACHE_VERSION:
                return cls(cache_path=cache_path)
            entries = raw.get("entries", {})
            if not isinstance(entries, dict):
                return cls(cache_path=cache_path)
            return cls(cache_path=cache_path, entries=dict(entries))
        except (OSError, ValueError, TypeError):
            return cls(cache_path=cache_path)

    def lookup(
        self,
        rel_posix: str,
        *,
        mtime_ns: int,
        size: int,
        source: str,
    ) -> dict[str, Any] | None:
        """Return cached metrics when file metadata and SHA256 match."""
        entry = self.entries.get(rel_posix)
        if not isinstance(entry, dict):
            self.misses += 1
            return None
        if entry.get("mtime_ns") == mtime_ns and entry.get("size") == size:
            if entry.get("sha256") == _hash_text(source):
                try:
                    restored = _deserialize_metrics(entry)
                    self.hits += 1
                    return restored
                except (KeyError, TypeError, ValueError):
                    pass
        self.misses += 1
        return None

    def store(
        self,
        rel_posix: str,
        *,
        mtime_ns: int,
        size: int,
        source: str,
        metrics: dict[str, Any],
        maintainability_index: float,
        classes: list[ClassMetric],
    ) -> None:
        """Record computed module metrics in the cache map."""
        self.entries[rel_posix] = _serialize_cached_entry(
            mtime_ns=mtime_ns,
            size=size,
            sha256=_hash_text(source),
            metrics=metrics,
            maintainability_index=maintainability_index,
            classes=classes,
        )

    def save(self) -> None:
        """Persist cache entries cleanly to disk."""
        self.cache_path.parent.mkdir(parents=True, exist_ok=True)
        payload = {"version": CACHE_VERSION, "entries": self.entries}
        self.cache_path.write_text(json.dumps(payload, indent=2), encoding="utf-8")
