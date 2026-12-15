"""AST import extraction and internal/external module resolution."""

from __future__ import annotations

import ast

from codeatlas.models import ImportEdge


def _is_type_checking_guard(test: ast.expr) -> bool:
    """Return True if an `if` condition represents `TYPE_CHECKING`."""
    if isinstance(test, ast.Name):
        return test.id == "TYPE_CHECKING"
    if isinstance(test, ast.Attribute):
        return test.attr == "TYPE_CHECKING"
    return False


def _resolve_existing_module(candidate: str, known_modules: set[str]) -> str | None:
    """Find the longest matching internal module prefix for a dotted import name."""
    parts = [part for part in candidate.split(".") if part]
    while parts:
        probe = ".".join(parts)
        if probe in known_modules:
            return probe
        parts.pop()
    return None


def _resolve_relative_base(module_name: str, is_package: bool, level: int) -> list[str] | None:
    """Resolve the package prefix for a relative import (`level >= 1`)."""
    pkg_parts = module_name.split(".") if is_package else module_name.split(".")[:-1]
    up = level - 1
    if up > len(pkg_parts):
        return None
    if up == 0:
        return pkg_parts
    return pkg_parts[: len(pkg_parts) - up]


class _ImportVisitor(ast.NodeVisitor):
    """Walks a module AST while tracking `if TYPE_CHECKING:` context."""

    def __init__(self) -> None:
        """Initialize raw import list and type-checking depth counter."""
        self.raw_imports: list[tuple[ast.Import | ast.ImportFrom, bool]] = []
        self._type_checking_depth = 0

    def visit_If(self, node: ast.If) -> None:
        """Track whether nested imports sit inside a `TYPE_CHECKING` branch."""
        is_guard = _is_type_checking_guard(node.test)
        if is_guard:
            self._type_checking_depth += 1
        try:
            for stmt in node.body:
                self.visit(stmt)
        finally:
            if is_guard:
                self._type_checking_depth -= 1
        for stmt in node.orelse:
            self.visit(stmt)

    def visit_Import(self, node: ast.Import) -> None:
        """Record standard `import x` statements."""
        self.raw_imports.append((node, self._type_checking_depth > 0))

    def visit_ImportFrom(self, node: ast.ImportFrom) -> None:
        """Record `from x import y` statements."""
        self.raw_imports.append((node, self._type_checking_depth > 0))


