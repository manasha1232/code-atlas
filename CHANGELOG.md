# Changelog

All notable changes to CodeAtlas are documented in this file.

## [0.3.0] - 2026-12-16

### Added
- Shields-style SVG status badge generator (`codeatlas.badges`, `codeatlas badge`, and `--badge`).
- OASIS SARIF 2.1.0 exporter (`codeatlas.sarif` and `--sarif`) for GitHub Code Scanning.
- AST class cohesion (`ClassMetric` / LCOM4) and module Maintainability Index (`codeatlas.cohesion`, `--min-mi`).
- Incremental file-hash analysis cache (`codeatlas.cache`, `--cache`) for faster repeated runs.
- `codeatlas init` subcommand to generate starter `.codeatlas.toml` configuration.
- Complexity distribution histogram, Maintainability Index column, and Copy Mermaid button in the HTML dashboard.

## [0.2.0] - 2026-12-15

### Added
- TOML configuration support via `.codeatlas.toml` and `pyproject.toml` (`[tool.codeatlas]`) using `tomllib`.
- New exporters in `codeatlas.exporters`: GitHub-flavored Markdown (`--markdown`), Mermaid dependency flowcharts (`--mermaid`), and RFC 4180 CSV (`--csv`).
- Baseline comparison engine (`codeatlas diff BASELINE`) with regression detection (`--fail-on-regression`).
- Additional CI gates (`--max-nesting`, `--max-fn-sloc`) and `--version` CLI flag.
- Hotspot search filtering and client-side JSON download button in the interactive HTML dashboard.

## [0.1.0] - 2026-12-15

### Added
- Initial release with AST McCabe cyclomatic complexity, nesting depth, token SLOC, and docstring coverage.
- Iterative Tarjan SCC circular dependency detection and `if TYPE_CHECKING:` edge isolation.
- Afferent/efferent coupling ($C_a$, $C_e$) and instability ($I$) metrics.
- Heuristic unreferenced top-level symbol scanner.
- Self-contained interactive HTML explorer and live `codeatlas serve` HTTP server.
