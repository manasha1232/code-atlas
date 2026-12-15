# SARIF 2.1.0 & GitHub Code Scanning

CodeAtlas exports static analysis findings in OASIS SARIF 2.1.0 JSON format for direct upload to GitHub Code Scanning.

## Generating a SARIF Report

```bash
codeatlas analyze src --sarif codeatlas.sarif
```

## Rule Catalog

| Rule ID | Name | Level | Trigger |
| --- | --- | --- | --- |
| `CA001` | `CircularDependency` | `error` | Strongly connected circular import cycle |
| `CA002` | `HighCyclomaticComplexity` | `warning` | Function cyclomatic complexity > 10 |
| `CA003` | `DeepControlFlowNesting` | `warning` | Function nesting depth > 4 |
| `CA004` | `UnusedTopLevelSymbol` | `note` | Unreferenced top-level function or class |

## GitHub Actions Workflow Snippet

```yaml
- name: Run CodeAtlas SARIF scan
  run: PYTHONPATH=src python -m codeatlas analyze src --sarif codeatlas.sarif

- name: Upload SARIF to GitHub Security
  uses: github/codeql-action/upload-sarif@v3
  with:
    sarif_file: codeatlas.sarif
```
