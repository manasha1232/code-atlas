"""Tests for dependency graph cycles, coupling metrics, and dead-symbol detection."""

from __future__ import annotations

import ast
import unittest

from codeatlas.graph import compute_coupling_metrics, find_cycles, find_unused_symbols
from codeatlas.models import ModuleReport


def _make_module(name: str, rel_path: str | None = None) -> ModuleReport:
    """Build a minimal `ModuleReport` for graph unit tests."""
    return ModuleReport(
        module_name=name,
        relative_path=rel_path or f"{name.replace('.', '/')}.py",
        loc=10,
        sloc=8,
        has_module_docstring=True,
        class_count=0,
        documented_symbols=1,
        total_documentable_symbols=1,
    )


class GraphTests(unittest.TestCase):
    """Verify Tarjan SCC cycle detection, coupling calculations, and unused symbol scan."""

    def test_acyclic_graph_has_no_cycles(self) -> None:
        """A strict DAG produces zero cycles and accurate Ca/Ce/Instability values."""
        mods = [_make_module("app"), _make_module("service"), _make_module("repo")]
        adj = {"app": {"service"}, "service": {"repo"}, "repo": set()}
        self.assertEqual(find_cycles(adj), [])
        compute_coupling_metrics(mods, adj)
        by_name = {m.module_name: m for m in mods}
        self.assertEqual((by_name["app"].afferent_coupling, by_name["app"].efferent_coupling), (0, 1))
        self.assertEqual(by_name["app"].instability, 1.0)
        self.assertEqual((by_name["service"].afferent_coupling, by_name["service"].efferent_coupling), (1, 1))
        self.assertEqual(by_name["service"].instability, 0.5)
        self.assertEqual((by_name["repo"].afferent_coupling, by_name["repo"].efferent_coupling), (1, 0))
        self.assertEqual(by_name["repo"].instability, 0.0)

    def test_detects_multi_node_and_self_cycles(self) -> None:
        """Tarjan SCC detects both multi-module cycles and direct self-imports."""
        adj = {
            "a": {"b"},
            "b": {"c"},
            "c": {"a"},
            "solo": {"solo"},
            "leaf": set(),
        }
        cycles = find_cycles(adj)
        self.assertEqual(len(cycles), 2)
        groups = [c.modules for c in cycles]
        self.assertIn(["a", "b", "c"], groups)
        self.assertIn(["solo"], groups)
        abc_cycle = next(c for c in cycles if c.modules == ["a", "b", "c"])
        self.assertEqual(abc_cycle.example_path, ["a", "b", "c", "a"])

    def test_unused_symbols_respects_exports_and_cross_module_refs(self) -> None:
        """Unreferenced helpers are flagged while exported and used symbols are preserved."""
        mod_a_src = '''
__all__ = ["exported_fn"]

def exported_fn():
    return 1

def used_across_modules():
    return 2

def dead_helper():
    return 3
'''
        mod_b_src = '''
from a import used_across_modules

def main():
    return used_across_modules()
'''
        parsed = [
            (_make_module("a", "a.py"), ast.parse(mod_a_src)),
            (_make_module("b", "b.py"), ast.parse(mod_b_src)),
        ]
        unused = find_unused_symbols(parsed)
        self.assertEqual(len(unused), 1)
        self.assertEqual(unused[0].symbol_name, "dead_helper")
        self.assertEqual(unused[0].module_name, "a")

    def test_star_import_suppresses_false_positive_unused_report(self) -> None:
        """Star imports disable heuristic dead-symbol flagging to avoid false positives."""
        parsed = [
            (_make_module("a", "a.py"), ast.parse("def maybe_used():\n    return 1\n")),
            (_make_module("b", "b.py"), ast.parse("from a import *\n")),
        ]
        self.assertEqual(find_unused_symbols(parsed), [])

    def test_isolated_nodes_have_zero_coupling_and_instability(self) -> None:
        """Isolated modules with no internal edges have Ca=0, Ce=0, and I=0.0."""
        mods = [_make_module("isolated_a"), _make_module("isolated_b")]
        adj = {"isolated_a": set(), "isolated_b": set()}
        compute_coupling_metrics(mods, adj)
        for mod in mods:
            self.assertEqual((mod.afferent_coupling, mod.efferent_coupling, mod.instability), (0, 0, 0.0))


if __name__ == "__main__":
    unittest.main()
