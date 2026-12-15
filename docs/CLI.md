# CLI & Configuration Reference

## Subcommands

### `codeatlas analyze [PATH]`

Analyze a Python repository and print a summary or export machine-readable reports.

| Flag | Description |
| --- | --- |
| `--config FILE` | Explicit TOML config file path |
| `--exclude PATTERN` | Repeatable glob pattern to skip files or directories |
| `--include-type-checking` | Include `if TYPE_CHECKING:` imports in cycle detection |
| `--cache` | Enable incremental `.codeatlas_cache.json` file caching |
| `--json [FILE]` | Write JSON report (`-` prints to stdout) |
| `--html FILE` | Write self-contained interactive HTML dashboard |
| `--markdown FILE` | Write GitHub-flavored Markdown report with Mermaid diagram |
| `--mermaid FILE` | Write standalone Mermaid flowchart |
| `--csv FILE` | Write per-module metrics CSV |
| `--sarif FILE` | Write OASIS SARIF 2.1.0 JSON for GitHub Code Scanning |
| `--badge FILE` | Write flat SVG health score badge |
| `--top N` | Limit complexity hotspots and unused symbol lists |
| `--fail-on-cycles` | Exit `1` if circular dependencies are detected |
| `--max-complexity N` | Exit `1` if max cyclomatic complexity exceeds `N` |
| `--max-nesting N` | Exit `1` if max control-flow nesting depth exceeds `N` |
| `--max-fn-sloc N` | Exit `1` if any function SLOC exceeds `N` |
| `--min-doc-coverage PCT` | Exit `1` if docstring coverage falls below `PCT` |
| `--min-mi MI` | Exit `1` if average Maintainability Index falls below `MI` |

### `codeatlas badge [PATH]`

Generate a standalone Shields-style SVG badge (`--metric health|complexity|docs|cycles`, `--output FILE`).

### `codeatlas init [PATH]`

Scaffold a starter `.codeatlas.toml` file in `PATH` (`--force` to overwrite).

### `codeatlas diff BASELINE [PATH]`

Compare current codebase metrics against a baseline JSON report created via `codeatlas analyze --json baseline.json`.

- `--json`: Output diff report as JSON
- `--fail-on-regression`: Exit `1` if circular dependencies increase, max complexity rises, or health score drops

### `codeatlas serve [PATH]`

Launch a local HTTP server (`127.0.0.1`) hosting the live interactive dashboard and `/api/report`.

- `--port PORT` (default `8765`)
- `--no-open`: Skip automatically opening the system browser

## Configuration File

CodeAtlas automatically discovers `.codeatlas.toml` or `[tool.codeatlas]` in `pyproject.toml`. See [examples/sample_config.toml](../examples/sample_config.toml) for a complete template.
