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


