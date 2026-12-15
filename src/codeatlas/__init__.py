"""CodeAtlas: zero-dependency Python architecture and complexity analyzer."""

from codeatlas._version import __version__
from codeatlas.analyzer import analyze_project
from codeatlas.badges import render_project_badge, render_svg_badge
from codeatlas.cache import AnalysisCache
from codeatlas.cohesion import collect_class_metrics, compute_maintainability_index
from codeatlas.config import CodeAtlasConfig, load_config
from codeatlas.diffing import DiffReport, ModuleDelta, compare_reports
from codeatlas.exporters import (
    format_csv_report,
    format_markdown_report,
    format_mermaid_graph,
)
from codeatlas.models import (
    ClassMetric,
    CycleReport,
    FunctionMetric,
    ModuleReport,
    ProjectReport,
    UnusedSymbol,
)
from codeatlas.sarif import build_sarif_dict, format_sarif_report

__all__ = [
    "AnalysisCache",
    "ClassMetric",
    "CodeAtlasConfig",
    "CycleReport",
    "DiffReport",
    "FunctionMetric",
    "ModuleDelta",
    "ModuleReport",
    "ProjectReport",
    "UnusedSymbol",
    "analyze_project",
    "build_sarif_dict",
    "collect_class_metrics",
    "compare_reports",
    "compute_maintainability_index",
    "format_csv_report",
    "format_markdown_report",
    "format_mermaid_graph",
    "format_sarif_report",
    "load_config",
    "render_project_badge",
    "render_svg_badge",
]
