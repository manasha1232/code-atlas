"""Tests for TOML configuration discovery and validation."""

from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from codeatlas.config import CodeAtlasConfig, load_config


class ConfigTests(unittest.TestCase):
    """Verify `.codeatlas.toml`, `pyproject.toml`, and validation errors."""

    def test_defaults_when_no_config_present(self) -> None:
        """Missing config files fall back to default `CodeAtlasConfig` values."""
        with tempfile.TemporaryDirectory() as tmp:
            cfg = load_config(tmp)
            self.assertEqual(cfg, CodeAtlasConfig())

    def test_loads_dot_codeatlas_before_pyproject(self) -> None:
        """`.codeatlas.toml` takes precedence over `pyproject.toml` when both exist."""
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "pyproject.toml").write_text(
                '[tool.codeatlas]\nmax_complexity = 20\n',
                encoding="utf-8",
            )
            (root / ".codeatlas.toml").write_text(
                'exclude = ["vendor/*"]\nfail_on_cycles = true\nmax_complexity = 12\nmax_nesting = 4\nmin_doc_coverage = 92.5\ntop = 7\n',
                encoding="utf-8",
            )
            cfg = load_config(root)
            self.assertEqual(cfg.exclude, ("vendor/*",))
            self.assertTrue(cfg.fail_on_cycles)
            self.assertEqual(cfg.max_complexity, 12)
            self.assertEqual(cfg.max_nesting, 4)
            self.assertEqual(cfg.min_doc_coverage, 92.5)
            self.assertEqual(cfg.top, 7)

    def test_loads_pyproject_tool_section_and_rejects_bad_types(self) -> None:
        """Validates `pyproject.toml` `[tool.codeatlas]` parsing and invalid types."""
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "pyproject.toml").write_text(
                '[tool.codeatlas]\ninclude_type_checking = true\nuse_cache = true\nmax_function_sloc = 45\nmin_maintainability = 55.5\n',
                encoding="utf-8",
            )
            cfg = load_config(root)
            self.assertTrue(cfg.include_type_checking)
            self.assertTrue(cfg.use_cache)
            self.assertEqual(cfg.max_function_sloc, 45)
            self.assertEqual(cfg.min_maintainability, 55.5)

            bad = root / "bad.toml"
            bad.write_text('max_complexity = "high"\n', encoding="utf-8")
            with self.assertRaises(ValueError):
                load_config(root, config_path=bad)


if __name__ == "__main__":
    unittest.main()
