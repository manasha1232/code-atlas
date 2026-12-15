"""Unit tests for AST import extraction and relative import resolution."""

from __future__ import annotations

import ast
import unittest

from codeatlas.imports import extract_import_edges


class ImportsTests(unittest.TestCase):
    """Verify relative climbs, submodule resolution, and external import extraction."""

    def test_relative_parent_climb_and_external_classification(self) -> None:
        """Relative imports resolve parent sibling modules while unknown ones stay external."""
        src = '''
import os.path
from ..core import engine
from . import sibling
from typing import TYPE_CHECKING
if TYPE_CHECKING:
    from ..models import Record
'''
        known = {"pkg", "pkg.core", "pkg.core.engine", "pkg.sub", "pkg.sub.worker", "pkg.sub.sibling", "pkg.models"}
        edges = extract_import_edges(ast.parse(src), "pkg.sub.worker", is_package=False, known_modules=known)
        internal = [(e.target, e.is_type_checking) for e in edges if e.is_internal]
        external = [e.target for e in edges if not e.is_internal]
        self.assertEqual(external, ["os", "typing"])
        self.assertIn(("pkg.core.engine", False), internal)
        self.assertIn(("pkg.sub.sibling", False), internal)
        self.assertIn(("pkg.models", True), internal)

    def test_out_of_bounds_relative_import_is_ignored_safely(self) -> None:
        """Relative imports climbing past package root do not crash."""
        src = "from ...missing import x\n"
        edges = extract_import_edges(ast.parse(src), "mod", is_package=False, known_modules={"mod"})
        self.assertEqual(edges, [])

    def test_aliased_package_and_submodule_imports(self) -> None:
        """Aliased imports resolve accurately to internal packages and submodules."""
        src = "import pkg.sub as sub_alias\nfrom pkg import core as c\n"
        known = {"pkg", "pkg.sub", "pkg.core"}
        edges = extract_import_edges(ast.parse(src), "pkg.app", is_package=False, known_modules=known)
        targets = sorted(e.target for e in edges if e.is_internal)
        self.assertEqual(targets, ["pkg.core", "pkg.sub"])


if __name__ == "__main__":
    unittest.main()
