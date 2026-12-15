# CLI & Configuration Reference

## Subcommands

### `codeatlas analyze [PATH]`

Analyze a Python repository and print a summary or export machine-readable reports.

| Flag | Description |
| --- | --- |
| `--config FILE` | Explicit TOML config file path |
| `--exclude PATTERN` | Repeatable glob pattern to skip files or directories |
| `--include-type-checking` | Include `if TYPE_CHECKING:` imports in cycle detection |
| `--json [FILE]` | Write JSON report (`-` prints to stdout) |
| `--html FILE` | Write self-contained interactive HTML dashboard |
| `--markdown FILE` | Write GitHub-flavored Markdown report with Mermaid diagram |
| `--mermaid FILE` | Write standalone Mermaid flowchart |
| `--csv FILE` | Write per-module metrics CSV |
| `--top N` | Limit complexity hotspots and unused symbol lists |
| `--fail-on-cycles` | Exit `1` if circular dependencies are detected |
| `--max-complexity N` | Exit `1` if max cyclomatic complexity exceeds `N` |
| `--max-nesting N` | Exit `1` if max control-flow nesting depth exceeds `N` |
| `--max-fn-sloc N` | Exit `1` if any function SLOC exceeds `N` |
| `--min-doc-coverage PCT` | Exit `1` if docstring coverage falls below `PCT` |

### `codeatlas diff BASELINE [PATH]`

Compare current codebase metrics against a baseline JSON report created via `codeatlas analyze --json baseline.json`.

- `--json`: Output diff report as JSON
- `--fail-on-regression`: Exit `1` if circular dependencies increase, max complexity rises, or health score drops

### `codeatlas serve [PATH]`

Launch a local HTTP server (`127.0.0.1`) hosting the live interactive dashboard and `/api/report`.

- `--port PORT` (default `8765`)
- `--no-open`: Skip automatically opening the system browser

## Configuration File

CodeAtlas automatically discovers `.codeatlas.toml` or `[tool.codeatlas]` in `pyproject.toml`:

```toml
[tool.codeatlas]
exclude = ["fixtures/*"]
include_type_checking = false
fail_on_cycles = true
max_complexity = 15
max_nesting = 5
min_doc_coverage = 90.0
top = 10
```

CLI flags always override values loaded from configuration files.
