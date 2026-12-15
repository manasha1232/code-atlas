"""CodeAtlas: zero-dependency Python architecture and complexity analyzer."""

from codeatlas.analyzer import analyze_project
from codeatlas.config import CodeAtlasConfig, load_config
from codeatlas.diffing import DiffReport, ModuleDelta, compare_reports
from codeatlas.exporters import (
    format_csv_report,
    format_markdown_report,
    format_mermaid_graph,
)
from codeatlas.models import (
    CycleReport,
    FunctionMetric,
    ModuleReport,
    ProjectReport,
    UnusedSymbol,
)

__all__ = [
    "CodeAtlasConfig",
    "CycleReport",
    "DiffReport",
    "FunctionMetric",
    "ModuleDelta",
    "ModuleReport",
    "ProjectReport",
    "UnusedSymbol",
    "analyze_project",
    "compare_reports",
    "format_csv_report",
    "format_markdown_report",
    "format_mermaid_graph",
    "load_config",
]

__version__ = "0.2.0"
