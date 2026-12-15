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


