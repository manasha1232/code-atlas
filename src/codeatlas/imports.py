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


def _compute_from_base(
    node: ast.ImportFrom,
    module_name: str,
    is_package: bool,
) -> tuple[str | None, bool]:
    """Compute dotted base target for an `ImportFrom` statement."""
    is_relative = node.level > 0
    if not is_relative:
        return node.module or "", False

    base_parts = _resolve_relative_base(module_name, is_package, node.level)
    if base_parts is None:
        return None, True
    if node.module:
        return ".".join([*base_parts, *node.module.split(".")]), True
    return ".".join(base_parts), True


def _match_internal_from_targets(
    base_candidate: str,
    names: list[ast.alias],
    is_relative: bool,
    known_modules: set[str],
) -> list[str]:
    """Resolve internal modules referenced by `from base import names...`."""
    resolved: list[str] = []
    for alias in names:
        if alias.name == "*":
            continue
        probe = f"{base_candidate}.{alias.name}" if base_candidate else alias.name
        if not base_candidate and not is_relative:
            continue
        matched_sub = _resolve_existing_module(probe, known_modules)
        if matched_sub is not None:
            resolved.append(matched_sub)

    if not resolved and base_candidate:
        matched_base = _resolve_existing_module(base_candidate, known_modules)
        if matched_base is not None:
            resolved.append(matched_base)
    return list(dict.fromkeys(resolved))


def _resolve_import_from(
    node: ast.ImportFrom,
    module_name: str,
    is_package: bool,
    known_modules: set[str],
    is_type_checking: bool,
) -> list[ImportEdge]:
    """Resolve an `ast.ImportFrom` node into internal or external `ImportEdge` entries."""
    base_candidate, is_relative = _compute_from_base(node, module_name, is_package)
    if base_candidate is None:
        return []

    alias_names = tuple(alias.name for alias in node.names)
    internal_targets = _match_internal_from_targets(
        base_candidate, node.names, is_relative, known_modules
    )
    if internal_targets:
        return [
            ImportEdge(
                target=target,
                is_internal=True,
                is_relative=is_relative,
                is_type_checking=is_type_checking,
                lineno=node.lineno,
                names=alias_names,
            )
            for target in internal_targets
        ]

    if not is_relative and base_candidate:
        return [
            ImportEdge(
                target=base_candidate.split(".")[0],
                is_internal=False,
                is_relative=False,
                is_type_checking=is_type_checking,
                lineno=node.lineno,
                names=alias_names,
            )
        ]
    return []


def extract_import_edges(
    tree: ast.Module,
    module_name: str,
    is_package: bool,
    known_modules: set[str],
) -> list[ImportEdge]:
    """Extract and classify all imports in a module as internal or external edges."""
    visitor = _ImportVisitor()
    visitor.visit(tree)

    edges: list[ImportEdge] = []
    for node, is_type_checking in visitor.raw_imports:
        if isinstance(node, ast.Import):
            for alias in node.names:
                matched = _resolve_existing_module(alias.name, known_modules)
                edges.append(
                    ImportEdge(
                        target=matched if matched is not None else alias.name.split(".")[0],
                        is_internal=matched is not None,
                        is_relative=False,
                        is_type_checking=is_type_checking,
                        lineno=node.lineno,
                    )
                )
        else:
            edges.extend(
                _resolve_import_from(
                    node,
                    module_name,
                    is_package,
                    known_modules,
                    is_type_checking,
                )
            )
    return edges
