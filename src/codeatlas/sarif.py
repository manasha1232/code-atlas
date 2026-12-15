"""OASIS SARIF 2.1.0 exporter for GitHub Code Scanning integration."""

from __future__ import annotations

import json
from typing import Any

from codeatlas._version import __version__
from codeatlas.models import ProjectReport

SARIF_SCHEMA = (
    "https://raw.githubusercontent.com/oasis-tcs/sarif-spec/master/"
    "Schemata/sarif-schema-2.1.0.json"
)

_SARIF_RULES: list[dict[str, Any]] = [
    {
        "id": "CA001",
        "name": "CircularDependency",
        "shortDescription": {"text": "Circular import dependency detected"},
        "defaultConfiguration": {"level": "error"},
    },
    {
        "id": "CA002",
        "name": "HighCyclomaticComplexity",
        "shortDescription": {"text": "Function exceeds cyclomatic complexity threshold"},
        "defaultConfiguration": {"level": "warning"},
    },
    {
        "id": "CA003",
        "name": "DeepControlFlowNesting",
        "shortDescription": {"text": "Function exceeds recommended control-flow nesting depth"},
        "defaultConfiguration": {"level": "warning"},
    },
    {
        "id": "CA004",
        "name": "UnusedTopLevelSymbol",
        "shortDescription": {"text": "Top-level function or class has no detected references"},
        "defaultConfiguration": {"level": "note"},
    },
]


