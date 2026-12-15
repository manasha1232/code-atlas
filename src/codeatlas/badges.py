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


