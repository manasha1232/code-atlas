# CodeAtlas

**Zero-dependency Python AST architecture, complexity, and circular dependency analyzer with an interactive HTML explorer.**

CodeAtlas parses Python codebases using only the Python 3.11+ standard library (`ast`, `tokenize`, `tomllib`, `csv`, `http.server`) to uncover circular imports, complexity hotspots, coupling instability, regressions against baselines, and unreferenced symbols.

---

## Features

- **Circular Import Detection (Tarjan's SCC):** Finds strongly connected dependency loops and prints concrete cycle paths (`a -> b -> c -> a`), while keeping `if TYPE_CHECKING:` imports isolated by default.
- **McCabe Cyclomatic Complexity & Nesting Depth:** Computes accurate per-function and per-method complexity (ignoring nested functions, treating `elif` chains cleanly at a single depth, and supporting `match/case`, `async def`, `try/except*`, and comprehensions).
- **Coupling & Instability Metrics:** Computes Robert C. Martin's Afferent Coupling ($C_a$), Efferent Coupling ($C_e$), and Instability ($I = C_e / (C_a + C_e)$) for every module.
- **Baseline Regression Diffing:** Compare current builds against a saved JSON baseline with `codeatlas diff baseline.json . --fail-on-regression`.
- **Multiple Export Formats:** Terminal summary, JSON, GitHub-flavored Markdown (`--markdown`), Mermaid diagrams (`--mermaid`), CSV (`--csv`), and self-contained interactive HTML dashboards (`--html`).
- **TOML Configuration & CI Quality Gates:** Configure thresholds in `.codeatlas.toml` or `pyproject.toml` (`[tool.codeatlas]`) and enforce `--fail-on-cycles`, `--max-complexity`, `--max-nesting`, `--max-fn-sloc`, and `--min-doc-coverage`.
- **Interactive HTML Explorer & Live Local Server:** Launch `codeatlas serve` for a force-directed module dependency graph with pan/zoom/drag, node inspection, hotspot filtering, JSON export, and one-click re-analysis.

---

## Architecture

```mermaid
flowchart LR
    CLI["cli.py / __main__.py"] --> Analyzer["analyzer.py"]
    CLI --> Config["config.py"]
    CLI --> Diffing["diffing.py"]
    CLI --> Exporters["exporters.py"]
    CLI --> Reporters["reporters.py"]
    CLI --> WebUI["web_ui.py"]
    Analyzer --> Complexity["complexity.py"]
    Analyzer --> Imports["imports.py"]
    Analyzer --> Graph["graph.py"]
    Complexity --> Models["models.py"]
    Imports --> Models
    Graph --> Models
    Diffing --> Models
    Exporters --> Models
    Reporters --> Models
    WebUI --> Models
    WebUI --> Analyzer
```

---

## Quickstart

Requires **Python 3.11+**. No third-party packages are needed.

```bash
PYTHONPATH=src python -m codeatlas analyze .
```

On Windows PowerShell:

```powershell
$env:PYTHONPATH = "src"
python -m codeatlas analyze .
```

Or install locally:

```bash
pip install -e .
codeatlas analyze path/to/project
```

---

## Common Commands

```bash
# Run with CI quality gates
codeatlas analyze . --fail-on-cycles --max-complexity 15 --max-nesting 5 --min-doc-coverage 90

# Export JSON, Markdown, Mermaid, CSV, and interactive HTML
codeatlas analyze . --json report.json --markdown REPORT.md --mermaid deps.mmd --csv modules.csv --html dashboard.html

# Compare against a baseline JSON snapshot
codeatlas diff report.json . --fail-on-regression

# Launch live interactive web UI
codeatlas serve . --port 8765
```

---

## Documentation

- [CLI & Configuration Reference](docs/CLI.md)
- [Metrics & Formulas Reference](docs/METRICS.md)
- [Contributing Guide](CONTRIBUTING.md)
- [Changelog](CHANGELOG.md)

---

## Running Tests

```bash
PYTHONPATH=src python -m unittest discover -s tests -v
```

---

## License

[MIT](LICENSE)
