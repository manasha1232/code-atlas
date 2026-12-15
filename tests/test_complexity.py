"""Tests for AST cyclomatic complexity, nesting depth, and SLOC metrics."""

from __future__ import annotations

import ast
import unittest

from codeatlas.complexity import collect_module_metrics, count_source_sloc


class ComplexityTests(unittest.TestCase):
    """Verify McCabe complexity, nesting depth, and docstring metrics."""

    def test_elif_chain_preserves_nesting_depth(self) -> None:
        """An if/elif/else chain increments complexity per branch at depth 1."""
        src = '''
def classify(x: int) -> str:
    """Classify integer sign."""
    if x > 0:
        return "pos"
    elif x < 0:
        return "neg"
    else:
        return "zero"
'''
        tree = ast.parse(src)
        metrics = collect_module_metrics(src, tree)
        fns = metrics["functions"]
        self.assertEqual(len(fns), 1)
        fn = fns[0]
        self.assertEqual(fn.cyclomatic_complexity, 3)
        self.assertEqual(fn.max_nesting, 1)
        self.assertTrue(fn.has_docstring)

    def test_nested_def_does_not_inflate_outer_function(self) -> None:
        """Nested functions are measured independently with qualified names."""
        src = '''
def outer(items):
    def inner(val):
        if val > 0 and val < 10:
            return val
        return 0
    return [inner(x) for x in items if x is not None]
'''
        tree = ast.parse(src)
        metrics = collect_module_metrics(src, tree)
        by_qname = {fn.qualified_name: fn for fn in metrics["functions"]}
        self.assertEqual(set(by_qname.keys()), {"outer", "outer.inner"})
        self.assertEqual(by_qname["outer"].cyclomatic_complexity, 2)  # 1 + comprehension if
        self.assertEqual(by_qname["outer"].max_nesting, 0)
        self.assertEqual(by_qname["outer.inner"].cyclomatic_complexity, 3)  # 1 + if + BoolOp
        self.assertEqual(by_qname["outer.inner"].max_nesting, 1)

    def test_match_try_async_and_sloc(self) -> None:
        """Async functions, try/except, and match/case compute expected complexity and SLOC."""
        src = '''
"""Module doc."""

class Worker:
    """Worker class."""

    async def run(self, jobs):
        """Run jobs."""
        # comment line
        total = 0
        async for job in jobs:
            try:
                match job:
                    case "fast":
                        total += 1
                    case "slow":
                        total += 2
                    case _:
                        total += 0
            except RuntimeError:
                total -= 1
        return total if total > 0 else 0
'''
        tree = ast.parse(src)
        metrics = collect_module_metrics(src, tree)
        self.assertEqual(metrics["class_count"], 1)
        self.assertEqual(metrics["documented_symbols"], 3)
        self.assertEqual(metrics["total_documentable_symbols"], 3)
        fn = metrics["functions"][0]
        self.assertEqual(fn.qualified_name, "Worker.run")
        self.assertTrue(fn.is_async)
        # 1 base + async for (1) + 2 non-wildcard match cases (2) + except (1) + IfExp (1) = 6
        self.assertEqual(fn.cyclomatic_complexity, 6)
        # async for (1) -> try (2) -> match (3)
        self.assertEqual(fn.max_nesting, 3)
        self.assertGreater(count_source_sloc(src), 10)

    def test_trystar_boolean_chains_and_while_else(self) -> None:
        """Python 3.11 except* handlers, boolean chains, and while/else add expected branches."""
        src = '''
def poll_events(items):
    """Process event batches."""
    idx = 0
    while idx < len(items):
        try:
            if items[idx] and (idx > 0 or idx == 0):
                idx += 1
        except* ValueError:
            idx += 1
        except* KeyError:
            idx += 2
    else:
        return idx
    return idx
'''
        tree = ast.parse(src)
        metrics = collect_module_metrics(src, tree)
        fn = metrics["functions"][0]
        # 1 base + while (1) + if (1) + `and` (1) + `or` (1) + 2 except* (2) = 7
        self.assertEqual(fn.cyclomatic_complexity, 7)
        self.assertEqual(fn.max_nesting, 3)

    def test_empty_function_and_multiline_strings(self) -> None:
        """Functions with only pass/docstrings have base complexity 1 and nesting 0."""
        src = '''
def stub():
    """Docstring spanning
    multiple lines."""
    pass
'''
        metrics = collect_module_metrics(src, ast.parse(src))
        fn = metrics["functions"][0]
        self.assertEqual(fn.cyclomatic_complexity, 1)
        self.assertEqual(fn.max_nesting, 0)
        self.assertTrue(fn.has_docstring)


if __name__ == "__main__":
    unittest.main()
