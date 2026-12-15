"""Shields-style flat SVG badge generator for CodeAtlas metrics."""

from __future__ import annotations

import html

from codeatlas.models import ProjectReport

_BADGE_COLORS = {
    "good": "#10b981",
    "warn": "#f59e0b",
    "bad": "#ef4444",
    "info": "#3b82f6",
}


def _estimate_text_width(text: str) -> int:
    """Estimate pixel width for Verdana 11px badge labels cleanly without font files."""
    narrow = set("iljtfrI1.,:;!|()[] ")
    wide = set("mwMWQGOD@%")
    width = 0.0
    for ch in text:
        if ch in narrow:
            width += 4.2
        elif ch in wide:
            width += 8.6
        elif ch.isupper():
            width += 7.2
        else:
            width += 6.4
    return max(24, round(width) + 12)


def _metric_color(metric: str, report: ProjectReport) -> tuple[str, str, str]:
    """Return `(label, value_text, hex_color)` for a supported project metric."""
    if metric == "health":
        score = report.health_score
        color = _BADGE_COLORS["good"] if score >= 85 else _BADGE_COLORS["warn"] if score >= 65 else _BADGE_COLORS["bad"]
        return "codeatlas health", f"{score}/100", color
    if metric == "complexity":
        cc = report.max_complexity
        color = _BADGE_COLORS["good"] if cc <= 10 else _BADGE_COLORS["warn"] if cc <= 15 else _BADGE_COLORS["bad"]
        return "max complexity", str(cc), color
    if metric == "docs":
        pct = report.docstring_coverage
        color = _BADGE_COLORS["good"] if pct >= 90 else _BADGE_COLORS["warn"] if pct >= 70 else _BADGE_COLORS["bad"]
        return "docstrings", f"{pct:.1f}%", color
    if metric == "cycles":
        count = len(report.cycles)
        color = _BADGE_COLORS["good"] if count == 0 else _BADGE_COLORS["bad"]
        return "circular deps", str(count), color
    raise ValueError(f"Unsupported badge metric '{metric}'. Choose from: health, complexity, docs, cycles.")


def render_svg_badge(label: str, value: str, color: str) -> str:
    """Render a self-contained flat SVG status badge."""
    safe_label = html.escape(label)
    safe_value = html.escape(value)
    safe_color = html.escape(color)
    left_w = _estimate_text_width(label)
    right_w = _estimate_text_width(value)
    total_w = left_w + right_w
    left_x = left_w / 2
    right_x = left_w + (right_w / 2)

    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{total_w}" height="20" role="img" '
        f'aria-label="{safe_label}: {safe_value}">\n'
        f"  <linearGradient id=\"s\" x2=\"0\" y2=\"100%\">\n"
        f'    <stop offset="0" stop-color="#bbb" stop-opacity=".1"/>\n'
        f'    <stop offset="1" stop-opacity=".1"/>\n'
        f"  </linearGradient>\n"
        f'  <clipPath id="r"><rect width="{total_w}" height="20" rx="3" fill="#fff"/></clipPath>\n'
        f'  <g clip-path="url(#r)">\n'
        f'    <rect width="{left_w}" height="20" fill="#1e293b"/>\n'
        f'    <rect x="{left_w}" width="{right_w}" height="20" fill="{safe_color}"/>\n'
        f'    <rect width="{total_w}" height="20" fill="url(#s)"/>\n'
        f"  </g>\n"
        f'  <g fill="#fff" text-anchor="middle" font-family="Verdana,Geneva,DejaVu Sans,sans-serif" '
        f'text-rendering="geometricPrecision" font-size="11">\n'
        f'    <text x="{left_x:.1f}" y="14" fill="#010101" fill-opacity=".3">{safe_label}</text>\n'
        f'    <text x="{left_x:.1f}" y="13">{safe_label}</text>\n'
        f'    <text x="{right_x:.1f}" y="14" fill="#010101" fill-opacity=".3">{safe_value}</text>\n'
        f'    <text x="{right_x:.1f}" y="13">{safe_value}</text>\n'
        f"  </g>\n"
        f"</svg>\n"
    )


def render_project_badge(report: ProjectReport, *, metric: str = "health") -> str:
    """Render an SVG badge summarizing a selected metric on `report`."""
    label, value, color = _metric_color(metric, report)
    return render_svg_badge(label, value, color)
