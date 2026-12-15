"""Tests for incremental AST file-hash cache."""

from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from codeatlas.analyzer import analyze_project
from codeatlas.cache import CACHE_FILENAME, AnalysisCache


class CacheTests(unittest.TestCase):
    """Verify cache hits, invalidation on source edits, and corrupt cache recovery."""

    def test_cache_hits_and_invalidates_on_edit(self) -> None:
        """Repeated analysis hits cache and recomputes accurately after file edits."""
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            target = root / "mod.py"
            target.write_text('"""Mod."""\ndef f():\n    """F."""\n    return 1\n', encoding="utf-8")

            first = analyze_project(root, use_cache=True)
            cache_file = root / CACHE_FILENAME
            self.assertTrue(cache_file.is_file())
            self.assertEqual(first.max_complexity, 1)

            second = analyze_project(root, use_cache=True)
            self.assertEqual(second.to_dict(), first.to_dict())

            target.write_text(
                '"""Mod."""\ndef f(x):\n    """F."""\n    if x > 0:\n        return 2\n    return 1\n',
                encoding="utf-8",
            )
            third = analyze_project(root, use_cache=True)
            self.assertEqual(third.max_complexity, 2)

    def test_corrupt_cache_file_recovers_cleanly(self) -> None:
        """Invalid JSON in cache file falls back cleanly to an empty cache."""
        with tempfile.TemporaryDirectory() as tmp:
            cache_file = Path(tmp) / CACHE_FILENAME
            cache_file.write_text("{not-valid-json", encoding="utf-8")
            cache = AnalysisCache.load(cache_file)
            self.assertEqual(cache.entries, {})


if __name__ == "__main__":
    unittest.main()
