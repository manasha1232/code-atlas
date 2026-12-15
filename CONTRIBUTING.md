# Contributing to CodeAtlas

Contributions, bug reports, and feature ideas are welcome!

## Development Setup

CodeAtlas uses pure Python 3.11+ standard library modules with zero external runtime dependencies.

```bash
git clone https://github.com/manasha1232/code-atlas.git
cd code-atlas
```

## Running Tests & Self-Checks

Before opening a pull request, verify that the test suite and CodeAtlas self-analysis gates pass:

```bash
PYTHONPATH=src python -m unittest discover -s tests -v
PYTHONPATH=src python -m codeatlas analyze src --fail-on-cycles --max-complexity 15 --max-nesting 5 --min-doc-coverage 95 --no-color
```

On Windows PowerShell:

```powershell
$env:PYTHONPATH = "src"
python -m unittest discover -s tests -v
python -m codeatlas analyze src --fail-on-cycles --max-complexity 15 --max-nesting 5 --min-doc-coverage 95 --no-color
```

## Code Style Guidelines

- Keep functions focused, shallowly nested, and well-typed (`from __future__ import annotations`).
- Add concise docstrings to every public and private module, class, and function.
- Avoid introducing circular dependencies inside `src/codeatlas/`.
- Add unit tests in `tests/` covering any new metrics, exporters, or CLI flags.

## Project Layout

- `src/codeatlas/`: Core analyzer (`complexity.py`, `imports.py`, `graph.py`, `cohesion.py`, `cache.py`, `analyzer.py`) and output layers (`reporters.py`, `exporters.py`, `sarif.py`, `badges.py`, `diffing.py`, `web_ui.py`, `cli.py`).
- `tests/`: Pure `unittest` suite mirroring each module.
- `docs/` & `examples/`: Reference guides and sample configuration files.
