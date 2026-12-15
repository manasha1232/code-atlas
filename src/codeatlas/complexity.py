"""AST-based cyclomatic complexity, nesting depth, and docstring metrics."""

from __future__ import annotations

import ast
import io
import tokenize

from codeatlas.models import FunctionMetric


def count_source_sloc(source: str, start_line: int = 1, end_line: int | None = None) -> int:
    """Count non-blank, non-comment code lines within an optional line range."""
    ignored_tokens = {
        tokenize.COMMENT,
        tokenize.NL,
        tokenize.NEWLINE,
        tokenize.INDENT,
        tokenize.DEDENT,
        tokenize.ENDMARKER,
        tokenize.ENCODING,
    }
    code_lines: set[int] = set()
    try:
        tokens = tokenize.generate_tokens(io.StringIO(source).readline)
        for tok in tokens:
            if tok.type in ignored_tokens or not tok.string.strip():
                continue
            line_start = tok.start[0]
            line_end = tok.end[0]
            for lineno in range(line_start, line_end + 1):
                if lineno >= start_line and (end_line is None or lineno <= end_line):
                    code_lines.add(lineno)
        return len(code_lines)
    except (tokenize.TokenError, IndentationError):
        lines = source.splitlines()
        slice_end = end_line if end_line is not None else len(lines)
        return sum(
            1
            for raw in lines[max(0, start_line - 1) : slice_end]
            if raw.strip() and not raw.lstrip().startswith("#")
        )


def _count_args(args: ast.arguments) -> int:
    """Count total declared parameters on a function signature."""
    count = len(args.posonlyargs) + len(args.args) + len(args.kwonlyargs)
    if args.vararg is not None:
        count += 1
    if args.kwarg is not None:
        count += 1
    return count


def _is_wildcard_case(node: ast.MatchCase) -> bool:
    """Return True if a match case is an unguarded catch-all wildcard (`case _:`)."""
    return (
        isinstance(node.pattern, ast.MatchAs)
        and node.pattern.pattern is None
        and node.guard is None
    )


class _FunctionMetricsVisitor(ast.NodeVisitor):
    """Computes McCabe complexity and nesting depth within a single function body."""

    def __init__(self) -> None:
        """Initialize complexity and nesting accumulators."""
        self.complexity = 1
        self.max_nesting = 0
        self._depth = 0

    def analyze_body(self, statements: list[ast.stmt]) -> None:
        """Visit top-level statements inside a function without entering nested defs."""
        for stmt in statements:
            self.visit(stmt)

    def _visit_block(self, statements: list[ast.stmt]) -> None:
        """Visit statements inside a control-flow block at incremented nesting depth."""
        self._depth += 1
        if self._depth > self.max_nesting:
            self.max_nesting = self._depth
        try:
            for stmt in statements:
                self.visit(stmt)
        finally:
            self._depth -= 1

    def visit_FunctionDef(self, node: ast.FunctionDef) -> None:
        """Stop recursion at nested function definitions."""

    def visit_AsyncFunctionDef(self, node: ast.AsyncFunctionDef) -> None:
        """Stop recursion at nested async function definitions."""

    def visit_ClassDef(self, node: ast.ClassDef) -> None:
        """Stop recursion at nested class definitions."""

    def visit_If(self, node: ast.If) -> None:
        """Count branch and handle `elif` chains at the same nesting level."""
        self.complexity += 1
        self.visit(node.test)
        self._visit_block(node.body)
        if len(node.orelse) == 1 and isinstance(node.orelse[0], ast.If):
            # Treat `elif` as sibling branch rather than extra nesting level.
            self.visit(node.orelse[0])
        elif node.orelse:
            self._visit_block(node.orelse)

    def visit_For(self, node: ast.For) -> None:
        """Count loop branch and inspect loop body and optional else clause."""
        self.complexity += 1
        self.visit(node.iter)
        self._visit_block(node.body)
        if node.orelse:
            self._visit_block(node.orelse)

    def visit_AsyncFor(self, node: ast.AsyncFor) -> None:
        """Count async loop branch and inspect body and optional else clause."""
        self.complexity += 1
        self.visit(node.iter)
        self._visit_block(node.body)
        if node.orelse:
            self._visit_block(node.orelse)

    def visit_While(self, node: ast.While) -> None:
        """Count while loop branch and inspect body and optional else clause."""
        self.complexity += 1
        self.visit(node.test)
        self._visit_block(node.body)
        if node.orelse:
            self._visit_block(node.orelse)

    def visit_With(self, node: ast.With) -> None:
        """Increase nesting depth for `with` context blocks."""
        for item in node.items:
            self.visit(item.context_expr)
        self._visit_block(node.body)

    def visit_AsyncWith(self, node: ast.AsyncWith) -> None:
        """Increase nesting depth for `async with` context blocks."""
        for item in node.items:
            self.visit(item.context_expr)
        self._visit_block(node.body)

    def visit_Try(self, node: ast.Try) -> None:
        """Inspect try, except, else, and finally blocks."""
        self._visit_try_parts(node)

    def visit_TryStar(self, node: ast.AST) -> None:
        """Inspect Python 3.11+ `try ... except*` blocks."""
        self._visit_try_parts(node)

    def _visit_try_parts(self, node: ast.AST) -> None:
        """Handle shared `Try` and `TryStar` sub-blocks uniformly."""
        self._visit_block(getattr(node, "body", []))
        for handler in getattr(node, "handlers", []):
            self.complexity += 1
            self._visit_block(handler.body)
        orelse = getattr(node, "orelse", [])
        if orelse:
            self._visit_block(orelse)
        finalbody = getattr(node, "finalbody", [])
        if finalbody:
            self._visit_block(finalbody)

    def visit_Match(self, node: ast.Match) -> None:
        """Inspect pattern-matching branches."""
        self.visit(node.subject)
        for case in node.cases:
            if not _is_wildcard_case(case):
                self.complexity += 1
            if case.guard is not None:
                self.visit(case.guard)
            self._visit_block(case.body)

    def visit_IfExp(self, node: ast.IfExp) -> None:
        """Count ternary conditional expressions."""
        self.complexity += 1
        self.generic_visit(node)

    def visit_BoolOp(self, node: ast.BoolOp) -> None:
        """Count short-circuit boolean operators (`and` / `or`)."""
        self.complexity += max(0, len(node.values) - 1)
        self.generic_visit(node)

    def visit_comprehension(self, node: ast.comprehension) -> None:
        """Count filter predicates inside list/set/dict comprehensions."""
        self.complexity += len(node.ifs)
        self.generic_visit(node)


