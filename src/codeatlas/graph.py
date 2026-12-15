"""Dependency graph analysis: Tarjan SCC cycles, coupling metrics, and dead symbols."""

from __future__ import annotations

import ast
from collections import deque

from codeatlas.models import CycleReport, ModuleReport, UnusedSymbol


def _shortest_cycle_in_scc(scc_nodes: list[str], adjacency: dict[str, set[str]]) -> list[str]:
    """Find a concrete shortest cycle path within a strongly connected component."""
    scc_set = set(scc_nodes)
    start = scc_nodes[0]
    if start in adjacency.get(start, ()):
        return [start, start]

    queue: deque[list[str]] = deque([[start]])
    visited: set[str] = set()
    while queue:
        path = queue.popleft()
        current = path[-1]
        for neighbor in sorted(adjacency.get(current, ())):
            if neighbor not in scc_set:
                continue
            if neighbor == start:
                return [*path, start]
            if neighbor not in visited:
                visited.add(neighbor)
                queue.append([*path, neighbor])
    return [*scc_nodes, start]


class _TarjanSolver:
    """Iterative Tarjan strongly connected components solver."""

    def __init__(self, adjacency: dict[str, set[str]]) -> None:
        """Initialize solver state for a directed module graph."""
        self.adjacency = adjacency
        self.index_counter = 0
        self.indices: dict[str, int] = {}
        self.lowlink: dict[str, int] = {}
        self.on_stack: set[str] = set()
        self.stack: list[str] = []
        self.cycles: list[CycleReport] = []

    def solve(self) -> list[CycleReport]:
        """Return sorted cyclic strongly connected components."""
        nodes = sorted(
            set(self.adjacency.keys())
            | {dst for dsts in self.adjacency.values() for dst in dsts}
        )
        for root in nodes:
            if root not in self.indices:
                self._visit_component(root)
        self.cycles.sort(key=lambda c: c.modules)
        return self.cycles

    def _push_node(self, node: str, call_stack: list[tuple[str, list[str], int]]) -> None:
        """Register a newly discovered node on both Tarjan and DFS stacks."""
        self.indices[node] = self.lowlink[node] = self.index_counter
        self.index_counter += 1
        self.stack.append(node)
        self.on_stack.add(node)
        call_stack.append((node, sorted(self.adjacency.get(node, ())), 0))

    def _pop_scc(self, root_node: str) -> list[str]:
        """Pop one strongly connected component up to `root_node`."""
        scc: list[str] = []
        while True:
            member = self.stack.pop()
            self.on_stack.remove(member)
            scc.append(member)
            if member == root_node:
                return scc

    def _visit_component(self, root: str) -> None:
        """Traverse a reachable subgraph iteratively and record cyclic SCCs."""
        call_stack: list[tuple[str, list[str], int]] = []
        self._push_node(root, call_stack)

        while call_stack:
            node, neighbors, idx = call_stack[-1]
            if idx < len(neighbors):
                neighbor = neighbors[idx]
                call_stack[-1] = (node, neighbors, idx + 1)
                if neighbor not in self.indices:
                    self._push_node(neighbor, call_stack)
                elif neighbor in self.on_stack:
                    self.lowlink[node] = min(self.lowlink[node], self.indices[neighbor])
                continue

            call_stack.pop()
            if call_stack:
                parent = call_stack[-1][0]
                self.lowlink[parent] = min(self.lowlink[parent], self.lowlink[node])
            if self.lowlink[node] == self.indices[node]:
                scc = self._pop_scc(node)
                is_self_loop = len(scc) == 1 and scc[0] in self.adjacency.get(scc[0], ())
                if len(scc) > 1 or is_self_loop:
                    ordered = sorted(scc)
                    self.cycles.append(
                        CycleReport(
                            modules=ordered,
                            example_path=_shortest_cycle_in_scc(ordered, self.adjacency),
                        )
                    )


def find_cycles(adjacency: dict[str, set[str]]) -> list[CycleReport]:
    """Detect circular dependencies via iterative Tarjan's Strongly Connected Components."""
    return _TarjanSolver(adjacency).solve()


def compute_coupling_metrics(
    modules: list[ModuleReport],
    adjacency: dict[str, set[str]],
) -> None:
    """Populate afferent coupling (Ca), efferent coupling (Ce), and instability (I)."""
    afferent: dict[str, int] = {mod.module_name: 0 for mod in modules}
    efferent: dict[str, int] = {mod.module_name: 0 for mod in modules}

    for src, targets in adjacency.items():
        filtered = {dst for dst in targets if dst != src and dst in afferent}
        if src in efferent:
            efferent[src] = len(filtered)
        for dst in filtered:
            afferent[dst] += 1

    for mod in modules:
        ca = afferent[mod.module_name]
        ce = efferent[mod.module_name]
        mod.afferent_coupling = ca
        mod.efferent_coupling = ce
        mod.instability = round(ce / (ca + ce), 3) if (ca + ce) > 0 else 0.0


def _extract_dunder_all(tree: ast.Module) -> set[str]:
    """Extract string literal entries assigned to `__all__` at module top level."""
    exported: set[str] = set()
    for stmt in tree.body:
        if not isinstance(stmt, ast.Assign):
            continue
        if not any(isinstance(t, ast.Name) and t.id == "__all__" for t in stmt.targets):
            continue
        if isinstance(stmt.value, (ast.List, ast.Tuple, ast.Set)):
            for elt in stmt.value.elts:
                if isinstance(elt, ast.Constant) and isinstance(elt.value, str):
                    exported.add(elt.value)
    return exported


def _collect_symbol_references(tree: ast.Module) -> set[str]:
    """Collect referenced symbol names from loads, attributes, and imports."""
    referenced_names: set[str] = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Name) and isinstance(node.ctx, ast.Load):
            referenced_names.add(node.id)
        elif isinstance(node, ast.Attribute):
            referenced_names.add(node.attr)
        elif isinstance(node, (ast.ImportFrom, ast.Import)):
            for alias in node.names:
                referenced_names.add(alias.name.split(".")[-1])
                if alias.asname:
                    referenced_names.add(alias.asname)
    return referenced_names


def _has_star_import(tree: ast.Module) -> bool:
    """Return True if a module contains `from ... import *`."""
    return any(
        isinstance(node, ast.ImportFrom) and any(alias.name == "*" for alias in node.names)
        for node in ast.walk(tree)
    )


def _is_test_module(module_name: str, relative_path: str) -> bool:
    """Return True if a module appears to belong to a test suite."""
    parts = relative_path.replace("\\", "/").split("/")
    filename = parts[-1]
    return (
        "tests" in parts[:-1]
        or "test" in parts[:-1]
        or filename.startswith("test_")
        or filename.endswith("_test.py")
        or module_name.startswith("tests.")
    )


def _is_exempt_symbol(stmt: ast.stmt, exported: set[str]) -> bool:
    """Return True if a top-level definition is exempt from unused-symbol reporting."""
    if not isinstance(stmt, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
        return True
    name = stmt.name
    if name in exported or name == "main" or name.startswith("test_"):
        return True
    if name.startswith("__") and name.endswith("__"):
        return True
    return isinstance(stmt, (ast.FunctionDef, ast.AsyncFunctionDef)) and bool(stmt.decorator_list)


def _scan_module_unused(
    mod: ModuleReport,
    tree: ast.Module,
    local_refs: set[str],
    all_refs: dict[str, set[str]],
) -> list[UnusedSymbol]:
    """Collect unreferenced top-level definitions in a single non-test module."""
    if _is_test_module(mod.module_name, mod.relative_path):
        return []
    if mod.relative_path.endswith("__init__.py") or mod.relative_path.endswith("__main__.py"):
        return []

    exported = _extract_dunder_all(tree)
    findings: list[UnusedSymbol] = []
    for stmt in tree.body:
        if _is_exempt_symbol(stmt, exported):
            continue
        name = getattr(stmt, "name")
        referrers = all_refs.get(name, set())
        used_elsewhere = any(ref_mod != mod.module_name for ref_mod in referrers)
        if not used_elsewhere and name not in local_refs:
            kind = "class" if isinstance(stmt, ast.ClassDef) else "function"
            findings.append(
                UnusedSymbol(
                    module_name=mod.module_name,
                    relative_path=mod.relative_path,
                    symbol_name=name,
                    kind=kind,
                    lineno=stmt.lineno,
                )
            )
    return findings


def find_unused_symbols(
    parsed_modules: list[tuple[ModuleReport, ast.Module]],
) -> list[UnusedSymbol]:
    """Heuristically identify top-level functions and classes with no project references."""
    per_module_refs: dict[str, set[str]] = {}
    all_external_refs: dict[str, set[str]] = {}

    for mod, tree in parsed_modules:
        if _has_star_import(tree):
            return []
        refs = _collect_symbol_references(tree)
        per_module_refs[mod.module_name] = refs
        for name in refs:
            all_external_refs.setdefault(name, set()).add(mod.module_name)

    unused: list[UnusedSymbol] = []
    for mod, tree in parsed_modules:
        unused.extend(
            _scan_module_unused(mod, tree, per_module_refs[mod.module_name], all_external_refs)
        )

    unused.sort(key=lambda item: (item.relative_path, item.lineno, item.symbol_name))
    return unused
