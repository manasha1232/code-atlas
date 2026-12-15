"""Self-contained interactive HTML architecture explorer and local HTTP server."""

from __future__ import annotations

import html
import json
import webbrowser
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any

from codeatlas.analyzer import analyze_project
from codeatlas.models import ProjectReport

_HTML_TEMPLATE = """<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8" />
<meta name="viewport" content="width=device-width, initial-scale=1" />
<title>CodeAtlas — __PROJECT_TITLE__</title>
<style>
  :root {
    --bg: #0b1020;
    --panel: #121931;
    --panel-2: #182240;
    --border: #26345f;
    --text: #e6ecff;
    --muted: #93a3c8;
    --accent: #5eead4;
    --accent-2: #60a5fa;
    --warn: #fbbf24;
    --danger: #fb7185;
    --ok: #34d399;
    --mono: ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, monospace;
    --sans: system-ui, -apple-system, Segoe UI, Roboto, Helvetica, Arial, sans-serif;
  }
  * { box-sizing: border-box; }
  body {
    margin: 0;
    font-family: var(--sans);
    background: radial-gradient(circle at top right, #162044 0%, var(--bg) 52%);
    color: var(--text);
    line-height: 1.45;
  }
  header {
    display: flex;
    flex-wrap: wrap;
    align-items: center;
    justify-content: space-between;
    gap: 12px;
    padding: 18px 26px;
    border-bottom: 1px solid var(--border);
    background: rgba(11, 16, 32, 0.85);
    backdrop-filter: blur(8px);
    position: sticky;
    top: 0;
    z-index: 20;
  }
  .brand { display: flex; align-items: center; gap: 12px; }
  .logo {
    width: 34px; height: 34px; border-radius: 10px;
    background: linear-gradient(135deg, var(--accent), var(--accent-2));
    color: #061224; font-weight: 800; display: grid; place-items: center;
    font-family: var(--mono); font-size: 15px;
  }
  h1 { margin: 0; font-size: 18px; letter-spacing: -0.01em; }
  .sub { font-size: 12px; color: var(--muted); font-family: var(--mono); }
  .actions { display: flex; align-items: center; gap: 10px; }
  button, input[type="search"] {
    background: var(--panel-2);
    color: var(--text);
    border: 1px solid var(--border);
    border-radius: 8px;
    padding: 7px 12px;
    font-size: 13px;
  }
  button { cursor: pointer; transition: border-color .15s, transform .1s; }
  button:hover { border-color: var(--accent); }
  button:active { transform: translateY(1px); }
  button.primary {
    background: linear-gradient(135deg, var(--accent), var(--accent-2));
    color: #061224; font-weight: 700; border: none;
  }
  main {
    max-width: 1440px;
    margin: 0 auto;
    padding: 20px 26px 40px;
    display: grid;
    gap: 18px;
  }
  .kpis {
    display: grid;
    grid-template-columns: repeat(auto-fit, minmax(150px, 1fr));
    gap: 12px;
  }
  .kpi {
    background: var(--panel);
    border: 1px solid var(--border);
    border-radius: 12px;
    padding: 14px 16px;
  }
  .kpi .label { font-size: 12px; color: var(--muted); text-transform: uppercase; letter-spacing: 0.04em; }
  .kpi .value { font-size: 24px; font-weight: 700; margin-top: 4px; font-family: var(--mono); }
  .kpi .hint { font-size: 11px; color: var(--muted); margin-top: 2px; }
  .grid-2 {
    display: grid;
    grid-template-columns: minmax(0, 2fr) minmax(300px, 1fr);
    gap: 18px;
  }
  @media (max-width: 980px) { .grid-2 { grid-template-columns: 1fr; } }
  .card {
    background: var(--panel);
    border: 1px solid var(--border);
    border-radius: 14px;
    overflow: hidden;
    display: flex;
    flex-direction: column;
  }
  .card-head {
    padding: 12px 16px;
    border-bottom: 1px solid var(--border);
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: 10px;
    background: rgba(24, 34, 64, 0.5);
  }
  .card-head h2 { margin: 0; font-size: 14px; font-weight: 600; }
  .card-body { padding: 14px 16px; }
  #graph-wrap { position: relative; height: 470px; background: #080d1a; }
  #graph-canvas { width: 100%; height: 100%; display: block; cursor: grab; }
  #graph-canvas:active { cursor: grabbing; }
  .graph-controls {
    position: absolute; right: 12px; bottom: 12px;
    display: flex; gap: 6px;
  }
  .legend {
    position: absolute; left: 12px; bottom: 12px;
    display: flex; gap: 12px; font-size: 11px; color: var(--muted);
    background: rgba(11, 16, 32, 0.8); padding: 6px 10px; border-radius: 8px;
    border: 1px solid var(--border);
  }
  .dot { display: inline-block; width: 9px; height: 9px; border-radius: 50%; margin-right: 5px; }
  .badge {
    display: inline-block; padding: 2px 8px; border-radius: 999px;
    font-size: 11px; font-family: var(--mono); font-weight: 600;
  }
  .badge-ok { background: rgba(52, 211, 153, 0.16); color: var(--ok); }
  .badge-warn { background: rgba(251, 191, 36, 0.16); color: var(--warn); }
  .badge-bad { background: rgba(251, 113, 133, 0.16); color: var(--danger); }
  .list { display: grid; gap: 8px; max-height: 410px; overflow-y: auto; }
  .item {
    background: var(--panel-2);
    border: 1px solid var(--border);
    border-radius: 10px;
    padding: 10px 12px;
    font-size: 13px;
  }
  .mono { font-family: var(--mono); }
  table { width: 100%; border-collapse: collapse; font-size: 13px; }
  th, td { padding: 9px 10px; border-bottom: 1px solid var(--border); text-align: left; }
  th {
    color: var(--muted); font-size: 11px; text-transform: uppercase;
    letter-spacing: 0.04em; cursor: pointer; user-select: none;
  }
  th:hover { color: var(--accent); }
  tr:hover td { background: rgba(96, 165, 250, 0.06); }
  .table-wrap { overflow-x: auto; max-height: 420px; }
  .inspector-empty { color: var(--muted); font-size: 13px; }
  .pill-row { display: flex; flex-wrap: wrap; gap: 6px; margin-top: 6px; }
  .pill {
    font-family: var(--mono); font-size: 11px; padding: 2px 7px;
    background: #0d1428; border: 1px solid var(--border); border-radius: 6px;
  }
</style>
</head>
<body>
<header>
  <div class="brand">
    <div class="logo">CA</div>
    <div>
      <h1 id="project-title">CodeAtlas</h1>
      <div class="sub" id="project-root"></div>
    </div>
  </div>
  <div class="actions">
    <input type="search" id="search-box" placeholder="Filter modules or functions..." />
    <button id="download-json-btn" title="Download report JSON">Export JSON</button>
    __REANALYZE_BTN__
  </div>
</header>

<main>
  <section class="kpis" id="kpi-row"></section>

  <section class="grid-2">
    <div class="card">
      <div class="card-head">
        <h2>Internal Module Dependency Graph</h2>
        <span class="sub" id="graph-stats"></span>
      </div>
      <div id="graph-wrap">
        <canvas id="graph-canvas"></canvas>
        <div class="legend">
          <span><span class="dot" style="background:#5eead4"></span>Healthy Module</span>
          <span><span class="dot" style="background:#fbbf24"></span>High Complexity (&gt;10)</span>
          <span><span class="dot" style="background:#fb7185"></span>In Cycle</span>
        </div>
        <div class="graph-controls">
          <button id="zoom-in" title="Zoom in">+</button>
          <button id="zoom-out" title="Zoom out">-</button>
          <button id="zoom-reset" title="Reset view">Reset</button>
        </div>
      </div>
    </div>

    <div class="card">
      <div class="card-head">
        <h2>Module Inspector</h2>
        <span class="sub" id="inspector-sub">Click a node or row</span>
      </div>
      <div class="card-body" id="inspector-body">
        <p class="inspector-empty">Select any module in the graph or table to inspect its dependencies, coupling metrics, and functions.</p>
      </div>
    </div>
  </section>

  <section class="grid-2">
    <div class="card">
      <div class="card-head">
        <h2>Modules Overview</h2>
        <span class="sub">Click column headers to sort</span>
      </div>
      <div class="table-wrap">
        <table id="modules-table">
          <thead>
            <tr>
              <th data-key="module_name">Module</th>
              <th data-key="sloc">SLOC</th>
              <th data-key="function_count">Fns</th>
              <th data-key="max_complexity">Max CC</th>
              <th data-key="avg_complexity">Avg CC</th>
              <th data-key="afferent_coupling">Ca</th>
              <th data-key="efferent_coupling">Ce</th>
              <th data-key="instability">Instability</th>
              <th data-key="docstring_coverage">Doc %</th>
            </tr>
          </thead>
          <tbody></tbody>
        </table>
      </div>
    </div>

    <div class="card">
      <div class="card-head">
        <h2>Circular Dependencies &amp; Signals</h2>
        <span class="sub" id="cycles-sub"></span>
      </div>
      <div class="card-body">
        <div class="list" id="cycles-list"></div>
      </div>
    </div>
  </section>

  <section class="grid-2">
    <div class="card">
      <div class="card-head">
        <h2>Top Complexity Hotspots</h2>
        <span class="sub">Ordered by McCabe Cyclomatic Complexity</span>
      </div>
      <div class="table-wrap">
        <table id="hotspots-table">
          <thead>
            <tr>
              <th>Function</th>
              <th>Location</th>
              <th>CC</th>
              <th>Nesting</th>
              <th>SLOC</th>
              <th>Doc</th>
            </tr>
          </thead>
          <tbody></tbody>
        </table>
      </div>
    </div>

    <div class="card">
      <div class="card-head">
        <h2>Unused Candidates &amp; External Deps</h2>
        <span class="sub">Heuristic scan</span>
      </div>
      <div class="card-body">
        <div class="list" id="extras-list"></div>
      </div>
    </div>
  </section>
</main>

