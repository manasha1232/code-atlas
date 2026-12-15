"""Class cohesion (LCOM-style) and Maintainability Index metrics via AST and tokens."""

from __future__ import annotations

import ast
import io
import math
import tokenize

from codeatlas.models import ClassMetric


def _compute_halstead_volume(source: str) -> float:
    """Approximate Halstead program volume from Python token operators and operands."""
    operators: list[str] = []
    operands: list[str] = []
    ignored = {
        tokenize.COMMENT,
        tokenize.NL,
        tokenize.NEWLINE,
        tokenize.INDENT,
        tokenize.DEDENT,
        tokenize.ENDMARKER,
        tokenize.ENCODING,
    }
    try:
        for tok in tokenize.generate_tokens(io.StringIO(source).readline):
            if tok.type in ignored or not tok.string.strip():
                continue
            if tok.type in (tokenize.OP,) or (tok.type == tokenize.NAME and tok.string in {
                "if", "elif", "else", "for", "while", "try", "except", "finally", "with",
                "return", "yield", "import", "from", "as", "in", "is", "not", "and", "or",
                "def", "class", "async", "await", "match", "case", "raise", "assert",
            }):
                operators.append(tok.string)
            else:
                operands.append(tok.string)
    except (tokenize.TokenError, IndentationError):
        return 1.0

    n1 = len(set(operators))
    n2 = len(set(operands))
    total_n = len(operators) + len(operands)
    vocab = n1 + n2
    if total_n <= 0 or vocab <= 1:
        return 1.0
    return max(1.0, total_n * math.log2(vocab))


def compute_maintainability_index(
    source: str,
    sloc: int,
    total_complexity: int,
) -> float:
    """Compute a normalized 0-100 Maintainability Index for a module."""
    if sloc <= 0:
        return 100.0
    volume = _compute_halstead_volume(source)
    avg_cc = max(1, total_complexity)
    raw = 171.0 - 5.2 * math.log(volume) - 0.23 * avg_cc - 16.2 * math.log(sloc)
    normalized = max(0.0, min(100.0, (raw / 171.0) * 100.0))
    return round(normalized, 1)


def _method_instance_attrs(method: ast.FunctionDef | ast.AsyncFunctionDef) -> set[str]:
    """Collect `self.<attr>` names accessed within a method body."""
    attrs: set[str] = set()
    for node in ast.walk(method):
        if isinstance(node, ast.Attribute) and isinstance(node.value, ast.Name):
            if node.value.id == "self":
                attrs.add(node.attr)
    return attrs


def _connected_method_components(method_attrs: list[set[str]]) -> int:
    """Count connected components among methods sharing `self` attributes (LCOM4)."""
    count = len(method_attrs)
    if count <= 1:
        return count

    visited = [False] * count
    components = 0
    for start in range(count):
        if visited[start]:
            continue
        components += 1
        stack = [start]
        visited[start] = True
        while stack:
            curr = stack.pop()
            for nxt in range(count):
                if not visited[nxt] and (method_attrs[curr] & method_attrs[nxt]):
                    visited[nxt] = True
                    stack.append(nxt)
    return components


def _analyze_class_node(node: ast.ClassDef) -> ClassMetric:
    """Compute method counts, attribute sharing, and LCOM4 cohesion score for one class."""
    methods = [
        stmt
        for stmt in node.body
        if isinstance(stmt, (ast.FunctionDef, ast.AsyncFunctionDef))
    ]
    public_methods = sum(1 for m in methods if not m.name.startswith("_"))
    attr_sets = [_method_instance_attrs(m) for m in methods]
    all_attrs = {attr for group in attr_sets for attr in group}

    non_dunder_attrs = [
        _method_instance_attrs(m)
        for m in methods
        if not (m.name.startswith("__") and m.name.endswith("__"))
    ]
    components = _connected_method_components(non_dunder_attrs)
    if len(non_dunder_attrs) <= 1:
        cohesion = 1.0
    else:
        cohesion = round(1.0 / max(1, components), 3)

    return ClassMetric(
        name=node.name,
        lineno=node.lineno,
        method_count=len(methods),
        public_method_count=public_methods,
        attribute_count=len(all_attrs),
        lcom_components=max(1, components) if non_dunder_attrs else 1,
        cohesion_score=cohesion,
        has_docstring=ast.get_docstring(node) is not None,
    )


def collect_class_metrics(tree: ast.Module) -> list[ClassMetric]:
    """Collect cohesion metrics for all top-level and nested classes in a module."""
    classes: list[ClassMetric] = []
    for node in ast.walk(tree):
        if isinstance(node, ast.ClassDef):
            classes.append(_analyze_class_node(node))
    classes.sort(key=lambda c: (c.lineno, c.name))
    return classes
