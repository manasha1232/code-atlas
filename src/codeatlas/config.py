"""Configuration discovery and TOML parsing for CodeAtlas."""

from __future__ import annotations

import tomllib
from dataclasses import dataclass
from pathlib import Path
from typing import Any


@dataclass(frozen=True, slots=True)
class CodeAtlasConfig:
    """Resolved project configuration settings for CodeAtlas."""

    exclude: tuple[str, ...] = ()
    include_type_checking: bool = False
    use_cache: bool = False
    fail_on_cycles: bool = False
    max_complexity: int | None = None
    max_nesting: int | None = None
    max_function_sloc: int | None = None
    min_doc_coverage: float | None = None
    min_maintainability: float | None = None
    top: int = 10


def _extract_section(raw: dict[str, Any], is_pyproject: bool) -> dict[str, Any]:
    """Extract the CodeAtlas config mapping from TOML data."""
    if is_pyproject:
        tool = raw.get("tool", {})
        return tool.get("codeatlas", {}) if isinstance(tool, dict) else {}
    if isinstance(raw.get("tool"), dict) and isinstance(raw["tool"].get("codeatlas"), dict):
        return raw["tool"]["codeatlas"]
    if isinstance(raw.get("codeatlas"), dict):
        return raw["codeatlas"]
    return raw


def _opt_int(section: dict[str, Any], key: str) -> int | None:
    """Read an optional integer setting from a TOML mapping."""
    value = section.get(key)
    if value is None:
        return None
    if isinstance(value, bool) or not isinstance(value, int):
        raise ValueError(f"Config key '{key}' must be an integer.")
    return value


def _opt_float(section: dict[str, Any], key: str) -> float | None:
    """Read an optional numeric setting as float from a TOML mapping."""
    value = section.get(key)
    if value is None:
        return None
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ValueError(f"Config key '{key}' must be a number.")
    return float(value)


def _parse_section(section: dict[str, Any]) -> CodeAtlasConfig:
    """Convert a validated TOML section dict into `CodeAtlasConfig`."""
    raw_exclude = section.get("exclude", [])
    if not isinstance(raw_exclude, list) or not all(isinstance(x, str) for x in raw_exclude):
        raise ValueError("Config key 'exclude' must be a list of strings.")

    top_val = section.get("top", 10)
    if isinstance(top_val, bool) or not isinstance(top_val, int) or top_val < 1:
        raise ValueError("Config key 'top' must be a positive integer.")

    return CodeAtlasConfig(
        exclude=tuple(raw_exclude),
        include_type_checking=bool(section.get("include_type_checking", False)),
        use_cache=bool(section.get("use_cache", False)),
        fail_on_cycles=bool(section.get("fail_on_cycles", False)),
        max_complexity=_opt_int(section, "max_complexity"),
        max_nesting=_opt_int(section, "max_nesting"),
        max_function_sloc=_opt_int(section, "max_function_sloc"),
        min_doc_coverage=_opt_float(section, "min_doc_coverage"),
        min_maintainability=_opt_float(section, "min_maintainability"),
        top=top_val,
    )


def load_config(
    root: str | Path,
    *,
    config_path: str | Path | None = None,
) -> CodeAtlasConfig:
    """Load configuration from an explicit path, `.codeatlas.toml`, or `pyproject.toml`."""
    if config_path is not None:
        explicit = Path(config_path)
        if not explicit.is_file():
            raise FileNotFoundError(f"Config file not found: {explicit}")
        data = tomllib.loads(explicit.read_text(encoding="utf-8"))
        section = _extract_section(data, is_pyproject=(explicit.name == "pyproject.toml"))
        return _parse_section(section)

    root_dir = Path(root)
    candidates = [
        (root_dir / ".codeatlas.toml", False),
        (root_dir / "pyproject.toml", True),
    ]
    for path, is_pyproject in candidates:
        if path.is_file():
            data = tomllib.loads(path.read_text(encoding="utf-8"))
            section = _extract_section(data, is_pyproject=is_pyproject)
            if section or not is_pyproject:
                return _parse_section(section)

    return CodeAtlasConfig()
