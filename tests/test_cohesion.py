"""Tests for Maintainability Index and AST class cohesion metrics."""

from __future__ import annotations

import ast
import unittest

from codeatlas.cohesion import collect_class_metrics, compute_maintainability_index


class CohesionTests(unittest.TestCase):
    """Verify LCOM4-style class cohesion and Maintainability Index scoring."""

    def test_cohesive_vs_split_classes(self) -> None:
        """Methods sharing `self` state form 1 component while disjoint ones split."""
        src = '''
class Cohesive:
    """Single responsibility class."""
    def __init__(self, x):
        self.x = x
    def inc(self):
        self.x += 1
    def get(self):
        return self.x

class Split:
    """Two disconnected responsibilities."""
    def a1(self):
        return self.alpha
    def a2(self):
        self.alpha = 1
    def b1(self):
        return self.beta
    def b2(self):
        self.beta = 2
'''
        metrics = {c.name: c for c in collect_class_metrics(ast.parse(src))}
        self.assertEqual(metrics["Cohesive"].lcom_components, 1)
        self.assertEqual(metrics["Cohesive"].cohesion_score, 1.0)
        self.assertEqual(metrics["Split"].lcom_components, 2)
        self.assertEqual(metrics["Split"].cohesion_score, 0.5)

    def test_maintainability_index_decreases_for_complex_large_code(self) -> None:
        """Simple short modules score higher MI than large complex modules."""
        simple_src = 'def add(a, b):\n    return a + b\n'
        complex_src = "\n".join(
            ["def big(x):"]
            + [f"    if x == {i} or x == {i + 1}:\n        x += {i}" for i in range(40)]
            + ["    return x"]
        )
        mi_simple = compute_maintainability_index(simple_src, sloc=2, total_complexity=1)
        mi_complex = compute_maintainability_index(complex_src, sloc=82, total_complexity=81)
        self.assertGreater(mi_simple, mi_complex)
        self.assertLessEqual(mi_simple, 100.0)
        self.assertGreaterEqual(mi_complex, 0.0)


if __name__ == "__main__":
    unittest.main()
