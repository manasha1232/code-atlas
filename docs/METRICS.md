# Metrics Reference

CodeAtlas computes structural, complexity, and documentation metrics directly from Python AST and token streams.

## Cyclomatic Complexity (McCabe)

Each function and method starts with a base complexity of `1` and increments for every branching path:

- `if` and `elif` statements (`+1` each)
- `for`, `async for`, and `while` loops (`+1` each)
- `except` / `except*` handlers (`+1` each)
- Ternary expressions (`a if cond else b`, `+1`)
- Short-circuit boolean operators (`and` / `or`, `+1` per extra operand)
- Comprehension filter predicates (`[x for x in xs if pred]`, `+1` per `if`)
- Pattern-matching cases (`case ...:` excluding unguarded catch-all `case _:`, `+1` each)

Nested functions and classes are measured separately with qualified names (for example `outer.inner` or `ClassName.method`) so inner helpers never inflate their enclosing function.

## Nesting Depth

Control-flow blocks (`if`, `for`, `while`, `with`, `try`, `match`) increase block nesting depth. Sequential `elif` branches share the same depth as their opening `if` instead of stacking linearly.

## Coupling & Instability

For every internal module $M$:

- **Afferent Coupling ($C_a$):** Number of internal modules that import $M$.
- **Efferent Coupling ($C_e$):** Number of internal modules that $M$ imports.
- **Instability ($I$):**

$$I = \frac{C_e}{C_a + C_e}$$

Values near `0.0` represent stable foundational modules depended on by many callers; values near `1.0` represent leaf modules that depend on others without incoming dependents.

## Health Score (0–100)

The project health score starts at `100` and deducts points for:

- Circular dependency groups (`-12` per strongly connected cycle group)
- High project average complexity (`> 5.0`) and peak complexity (`> 15`)
- Missing docstring coverage across modules, classes, and functions
- High ratios of unreferenced top-level symbol candidates

## Maintainability & Class Cohesion

CodeAtlas also tracks per-module **Maintainability Index** (`0–100`, derived from token Halstead volume, SLOC, and cyclomatic complexity) and **LCOM4 class cohesion** (`1 / connected_components`). See [COHESION.md](COHESION.md) for exact formulas.
