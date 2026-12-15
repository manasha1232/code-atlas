# CodeAtlas

**Zero-dependency Python AST architecture, complexity, cohesion, and circular dependency analyzer with an interactive HTML explorer.**

CodeAtlas parses Python codebases using only the Python 3.11+ standard library (`ast`, `tokenize`, `tomllib`, `csv`, `http.server`) to uncover circular imports, complexity hotspots, coupling instability, maintainability trends, SARIF security findings, and unreferenced symbols.

---

## Features

- **Circular Import Detection (Tarjan's SCC):** Finds strongly connected dependency loops and prints concrete cycle paths (`a -> b -> c -> a`), while keeping `if TYPE_CHECKING:` imports isolated by default.
- **McCabe Cyclomatic Complexity & Nesting Depth:** Computes accurate per-function and per-method complexity (ignoring nested functions, treating `elif` chains cleanly at a single depth, and supporting `match/case`, `async def`, `try/except*`, and comprehensions).
- **Maintainability Index & Class Cohesion (LCOM4):** Measures Halstead-based module maintainability (`0–100`) and per-class method/attribute cohesion.
- **Coupling & Instability Metrics:** Computes Robert C. Martin's Afferent Coupling ($C_a$), Efferent Coupling ($C_e$), and Instability ($I = C_e / (C_a + C_e)$) for every module.
- **Incremental AST Cache (`--cache`):** Speeds up repeated scans by caching unchanged files keyed by path, mtime, size, and SHA256.
- **SARIF 2.1.0 & SVG Badges:** Export OASIS SARIF (`--sarif`) for GitHub Code Scanning or generate Shields-style SVG badges (`codeatlas badge`).
- **Baseline Regression Diffing:** Compare current builds against a saved JSON baseline with `codeatlas diff baseline.json . --fail-on-regression`.
- **Multiple Export Formats:** Terminal summary, JSON, Markdown (`--markdown`), Mermaid (`--mermaid`), CSV (`--csv`), SARIF (`--sarif`), SVG badge (`--badge`), and interactive HTML (`--html`).
- **TOML Configuration & CI Quality Gates:** Scaffold `.codeatlas.toml` via `codeatlas init` and enforce `--fail-on-cycles`, `--max-complexity`, `--max-nesting`, `--max-fn-sloc`, `--min-doc-coverage`, and `--min-mi`.
- **Interactive HTML Explorer & Live Local Server:** Launch `codeatlas serve` for a force-directed module graph, complexity distribution histogram, module inspector, hotspot search, Copy Mermaid, and JSON export.

---

## Architecture

```mermaid
flowchart LR
    CLI["cli.py / __main__.py"] --> Analyzer["analyzer.py"]
    CLI --> Config["config.py"]
    CLI --> Diffing["diffing.py"]
    CLI --> Exporters["exporters.py"]
    CLI --> Sarif["sarif.py"]
    CLI --> Badges["badges.py"]
    CLI --> Reporters["reporters.py"]
    CLI --> WebUI["web_ui.py"]
    Analyzer --> Complexity["complexity.py"]
    Analyzer --> Cohesion["cohesion.py"]
    Analyzer --> Cache["cache.py"]
    Analyzer --> Imports["imports.py"]
    Analyzer --> Graph["graph.py"]
    Complexity --> Models["models.py"]
    Cohesion --> Models
    Cache --> Models
    Imports --> Models
    Graph --> Models
    Diffing --> Models
    Exporters --> Models
    Sarif --> Models
    Badges --> Models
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
# Scaffold starter configuration
codeatlas init .

# Run with CI quality gates and incremental cache
codeatlas analyze . --cache --fail-on-cycles --max-complexity 15 --max-nesting 5 --min-doc-coverage 90 --min-mi 20

# Export JSON, Markdown, Mermaid, CSV, SARIF, SVG badge, and HTML
codeatlas analyze . --json report.json --markdown REPORT.md --mermaid deps.mmd --csv modules.csv --sarif codeatlas.sarif --badge health.svg --html dashboard.html

# Generate standalone SVG health badge
codeatlas badge . --metric health -o health.svg

# Compare against a baseline JSON snapshot
codeatlas diff report.json . --fail-on-regression

# Launch live interactive web UI
codeatlas serve . --port 8765
```

---

## Documentation

- [CLI & Configuration Reference](docs/CLI.md)
- [Metrics & Formulas Reference](docs/METRICS.md)
- [Maintainability & Cohesion Guide](docs/COHESION.md)
- [SARIF GitHub Code Scanning Guide](docs/SARIF.md)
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
