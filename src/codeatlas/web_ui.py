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
    <button id="copy-mermaid-btn" title="Copy Mermaid dependency graph">Copy Mermaid</button>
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
              <th data-key="maintainability_index">MI</th>
              <th data-key="docstring_coverage">Doc %</th>
            </tr>
          </thead>
          <tbody></tbody>
        </table>
      </div>
    </div>

    <div class="card">
      <div class="card-head">
        <h2>Circular Dependencies &amp; Complexity Distribution</h2>
        <span class="sub" id="cycles-sub"></span>
      </div>
      <div class="card-body">
        <div style="margin-bottom:12px">
          <canvas id="cc-hist-canvas" style="width:100%;height:150px;display:block;background:#080d1a;border-radius:10px;border:1px solid var(--border)"></canvas>
        </div>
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

<script>
let REPORT = __REPORT_JSON__;
const LIVE_MODE = __LIVE_MODE__;
let sortKey = "max_complexity";
let sortAsc = false;
let filterText = "";
let selectedModule = null;

function esc(value) {
  return String(value)
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;");
}

function badgeClass(value, warnAt, badAt) {
  if (value >= badAt) return "badge-bad";
  if (value >= warnAt) return "badge-warn";
  return "badge-ok";
}

function renderKPIs() {
  const s = REPORT.summary;
  const healthClass = s.health_score >= 85 ? "badge-ok" : s.health_score >= 65 ? "badge-warn" : "badge-bad";
  const cards = [
    { label: "Health Score", value: `<span class="badge ${healthClass}" style="font-size:18px;padding:4px 10px">${s.health_score}/100</span>`, hint: "Architecture & complexity" },
    { label: "Modules", value: s.module_count, hint: `${s.skipped_file_count} skipped` },
    { label: "Code SLOC", value: s.total_sloc, hint: `${s.total_loc} total LOC` },
    { label: "Functions", value: s.total_functions, hint: `Avg CC ${s.avg_complexity}` },
    { label: "Max Complexity", value: s.max_complexity, hint: "McCabe threshold 10" },
    { label: "Maintainability", value: `${s.avg_maintainability ?? 100}`, hint: "Avg MI (0-100)" },
    { label: "Circular Deps", value: s.cycle_count, hint: s.cycle_count === 0 ? "Acyclic graph" : "Cycles detected" },
    { label: "Doc Coverage", value: `${s.docstring_coverage}%`, hint: "Modules, classes, fns" }
  ];
  document.getElementById("kpi-row").innerHTML = cards.map(c =>
    `<div class="kpi"><div class="label">${c.label}</div><div class="value">${c.value}</div><div class="hint">${c.hint}</div></div>`
  ).join("");
}

function renderInspector(modName) {
  selectedModule = modName;
  const mod = REPORT.modules.find(m => m.module_name === modName);
  const body = document.getElementById("inspector-body");
  if (!mod) {
    document.getElementById("inspector-sub").textContent = "Click a node or row";
    body.innerHTML = `<p class="inspector-empty">Select any module in the graph or table to inspect its dependencies, coupling metrics, and functions.</p>`;
    return;
  }
  const dependents = REPORT.modules
    .filter(m => m.internal_imports.includes(mod.module_name))
    .map(m => m.module_name);
  document.getElementById("inspector-sub").textContent = mod.relative_path;
  const fnItems = mod.functions.slice(0, 12).map(fn =>
    `<div class="item">
      <div style="display:flex;justify-content:space-between;gap:8px">
        <span class="mono">${esc(fn.qualified_name)}</span>
        <span class="badge ${badgeClass(fn.cyclomatic_complexity, 8, 15)}">CC ${fn.cyclomatic_complexity}</span>
      </div>
      <div class="sub">L${fn.lineno}-${fn.end_lineno} · depth ${fn.max_nesting} · sloc ${fn.sloc}</div>
    </div>`
  ).join("");
  body.innerHTML = `
    <div style="display:grid;gap:10px">
      <div>
        <div class="mono" style="font-size:15px;font-weight:700">${esc(mod.module_name)}</div>
        <div class="sub">SLOC ${mod.sloc} · MI=${mod.maintainability_index ?? 100} · Ca=${mod.afferent_coupling} · Ce=${mod.efferent_coupling} · I=${mod.instability} · Docs ${mod.docstring_coverage}%</div>
      </div>
      <div>
        <div class="sub">Imports (${mod.internal_imports.length} internal, ${mod.external_imports.length} external)</div>
        <div class="pill-row">${mod.internal_imports.map(i => `<span class="pill">${esc(i)}</span>`).join("") || '<span class="sub">None</span>'}</div>
      </div>
      <div>
        <div class="sub">Imported By (${dependents.length})</div>
        <div class="pill-row">${dependents.map(d => `<span class="pill">${esc(d)}</span>`).join("") || '<span class="sub">None</span>'}</div>
      </div>
      <div>
        <div class="sub">Functions (${mod.functions.length})</div>
        <div class="list" style="max-height:200px;margin-top:6px">${fnItems || '<span class="sub">No functions</span>'}</div>
      </div>
    </div>`;
}

function renderTables() {
  const query = filterText.trim().toLowerCase();
  const filtered = REPORT.modules.filter(m =>
    !query || m.module_name.toLowerCase().includes(query) || m.relative_path.toLowerCase().includes(query)
  );
  filtered.sort((a, b) => {
    const va = a[sortKey];
    const vb = b[sortKey];
    if (typeof va === "string") return sortAsc ? va.localeCompare(vb) : vb.localeCompare(va);
    return sortAsc ? va - vb : vb - va;
  });

  const tbody = document.querySelector("#modules-table tbody");
  tbody.innerHTML = filtered.map(m => `
    <tr data-mod="${esc(m.module_name)}" style="cursor:pointer">
      <td class="mono">${esc(m.module_name)}</td>
      <td>${m.sloc}</td>
      <td>${m.function_count}</td>
      <td><span class="badge ${badgeClass(m.max_complexity, 8, 15)}">${m.max_complexity}</span></td>
      <td>${m.avg_complexity}</td>
      <td>${m.afferent_coupling}</td>
      <td>${m.efferent_coupling}</td>
      <td>${m.instability}</td>
      <td>${m.maintainability_index ?? 100}</td>
      <td>${m.docstring_coverage}%</td>
    </tr>
  `).join("");

  tbody.querySelectorAll("tr").forEach(tr => {
    tr.addEventListener("click", () => {
      renderInspector(tr.dataset.mod);
      drawGraph();
    });
  });

  const hbody = document.querySelector("#hotspots-table tbody");
  const filteredHotspots = REPORT.top_complex_functions.filter(fn =>
    !query ||
    fn.qualified_name.toLowerCase().includes(query) ||
    fn.relative_path.toLowerCase().includes(query)
  );
  hbody.innerHTML = filteredHotspots.map(fn => `
    <tr>
      <td class="mono">${esc(fn.qualified_name)}</td>
      <td class="mono sub">${esc(fn.relative_path)}:${fn.lineno}</td>
      <td><span class="badge ${badgeClass(fn.cyclomatic_complexity, 8, 15)}">${fn.cyclomatic_complexity}</span></td>
      <td>${fn.max_nesting}</td>
      <td>${fn.sloc}</td>
      <td>${fn.has_docstring ? "Yes" : "No"}</td>
    </tr>
  `).join("");
}

function renderSignals() {
  const cList = document.getElementById("cycles-list");
  document.getElementById("cycles-sub").textContent = `${REPORT.cycles.length} cycle group(s)`;
  if (!REPORT.cycles.length) {
    cList.innerHTML = `<div class="item"><span class="badge badge-ok">Clean DAG</span> No circular imports detected across internal modules.</div>`;
  } else {
    cList.innerHTML = REPORT.cycles.map((c, idx) =>
      `<div class="item">
        <div><span class="badge badge-bad">Cycle ${idx + 1}</span> (${c.modules.length} modules)</div>
        <div class="mono" style="margin-top:6px;font-size:12px">${c.example_path.map(esc).join(" &rarr; ")}</div>
      </div>`
    ).join("");
  }

  const extras = [];
  for (const sym of REPORT.unused_symbols.slice(0, 20)) {
    extras.push(`<div class="item"><span class="badge badge-warn">Unused ${esc(sym.kind)}</span> <span class="mono">${esc(sym.relative_path)}:${sym.lineno}</span> &rarr; <b>${esc(sym.symbol_name)}</b></div>`);
  }
  if (!REPORT.unused_symbols.length) {
    extras.push(`<div class="item"><span class="badge badge-ok">No dead symbols</span> No unreferenced top-level functions or classes detected.</div>`);
  }
  if (REPORT.external_dependencies.length) {
    const pills = REPORT.external_dependencies.map(d => `<span class="pill">${esc(d.package)} (${d.dependents})</span>`).join("");
    extras.push(`<div class="item"><div class="sub" style="margin-bottom:6px">External Imports</div><div class="pill-row">${pills}</div></div>`);
  }
  document.getElementById("extras-list").innerHTML = extras.join("");
}

// Interactive force-directed dependency graph renderer.
let nodes = [];
let edges = [];
let cyclePairs = new Set();
let cycleNodeSet = new Set();
let cam = { x: 0, y: 0, scale: 1 };
let draggingNode = null;
let panning = false;
let lastMouse = { x: 0, y: 0 };

function buildGraphModel() {
  cyclePairs = new Set();
  cycleNodeSet = new Set();
  for (const c of REPORT.cycles) {
    const s = new Set(c.modules);
    c.modules.forEach(m => cycleNodeSet.add(m));
    for (const m of c.modules) {
      const mod = REPORT.modules.find(x => x.module_name === m);
      if (!mod) continue;
      for (const dst of mod.internal_imports) {
        if (s.has(dst)) cyclePairs.add(`${m}=>${dst}`);
      }
    }
  }

  const count = Math.max(1, REPORT.modules.length);
  nodes = REPORT.modules.map((m, i) => {
    const angle = (i / count) * Math.PI * 2;
    const radius = 140 + (i % 3) * 45;
    return {
      id: m.module_name,
      shortName: m.module_name.split(".").pop(),
      x: Math.cos(angle) * radius,
      y: Math.sin(angle) * radius,
      vx: 0, vy: 0,
      maxCC: m.max_complexity,
      sloc: m.sloc,
      r: Math.max(11, Math.min(24, 10 + Math.sqrt(m.sloc) * 0.45))
    };
  });
  const byId = new Map(nodes.map(n => [n.id, n]));
  edges = [];
  for (const m of REPORT.modules) {
    for (const dst of m.internal_imports) {
      if (byId.has(dst)) {
        edges.push({ src: byId.get(m.module_name), dst: byId.get(dst), cyclic: cyclePairs.has(`${m.module_name}=>${dst}`) });
      }
    }
  }
  document.getElementById("graph-stats").textContent = `${nodes.length} nodes · ${edges.length} edges`;
  for (let step = 0; step < 120; step++) simulateStep();
}

function simulateStep() {
  const kRepel = 3800;
  for (let i = 0; i < nodes.length; i++) {
    for (let j = i + 1; j < nodes.length; j++) {
      const dx = nodes[j].x - nodes[i].x || 0.1;
      const dy = nodes[j].y - nodes[i].y || 0.1;
      const dist2 = dx * dx + dy * dy + 25;
      const f = kRepel / dist2;
      const dist = Math.sqrt(dist2);
      const fx = (dx / dist) * f;
      const fy = (dy / dist) * f;
      nodes[i].vx -= fx; nodes[i].vy -= fy;
      nodes[j].vx += fx; nodes[j].vy += fy;
    }
  }
  for (const e of edges) {
    const dx = e.dst.x - e.src.x;
    const dy = e.dst.y - e.src.y;
    const dist = Math.sqrt(dx * dx + dy * dy) || 1;
    const f = (dist - 120) * 0.03;
    const fx = (dx / dist) * f;
    const fy = (dy / dist) * f;
    e.src.vx += fx; e.src.vy += fy;
    e.dst.vx -= fx; e.dst.vy -= fy;
  }
  for (const n of nodes) {
    if (n === draggingNode) continue;
    n.vx = (n.vx - n.x * 0.008) * 0.82;
    n.vy = (n.vy - n.y * 0.008) * 0.82;
    n.x += n.vx;
    n.y += n.vy;
  }
}

function drawGraph() {
  const canvas = document.getElementById("graph-canvas");
  const rect = canvas.getBoundingClientRect();
  const dpr = window.devicePixelRatio || 1;
  if (canvas.width !== Math.floor(rect.width * dpr) || canvas.height !== Math.floor(rect.height * dpr)) {
    canvas.width = Math.floor(rect.width * dpr);
    canvas.height = Math.floor(rect.height * dpr);
  }
  const ctx = canvas.getContext("2d");
  ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
  ctx.clearRect(0, 0, rect.width, rect.height);
  ctx.save();
  ctx.translate(rect.width / 2 + cam.x, rect.height / 2 + cam.y);
  ctx.scale(cam.scale, cam.scale);

  const q = filterText.trim().toLowerCase();
  for (const e of edges) {
    const hi = selectedModule && (e.src.id === selectedModule || e.dst.id === selectedModule);
    ctx.strokeStyle = e.cyclic ? "#fb7185" : hi ? "#60a5fa" : "rgba(147, 163, 200, 0.28)";
    ctx.lineWidth = e.cyclic || hi ? 2 : 1.1;
    ctx.beginPath();
    ctx.moveTo(e.src.x, e.src.y);
    ctx.lineTo(e.dst.x, e.dst.y);
    ctx.stroke();

    const angle = Math.atan2(e.dst.y - e.src.y, e.dst.x - e.src.x);
    const ax = e.dst.x - Math.cos(angle) * (e.dst.r + 4);
    const ay = e.dst.y - Math.sin(angle) * (e.dst.r + 4);
    ctx.fillStyle = ctx.strokeStyle;
    ctx.beginPath();
    ctx.moveTo(ax, ay);
    ctx.lineTo(ax - Math.cos(angle - 0.35) * 7, ay - Math.sin(angle - 0.35) * 7);
    ctx.lineTo(ax - Math.cos(angle + 0.35) * 7, ay - Math.sin(angle + 0.35) * 7);
    ctx.closePath();
    ctx.fill();
  }

  for (const n of nodes) {
    const dim = q && !n.id.toLowerCase().includes(q);
    ctx.globalAlpha = dim ? 0.22 : 1;
    const fill = cycleNodeSet.has(n.id) ? "#fb7185" : n.maxCC > 10 ? "#fbbf24" : "#5eead4";
    ctx.beginPath();
    ctx.arc(n.x, n.y, n.r, 0, Math.PI * 2);
    ctx.fillStyle = fill;
    ctx.fill();
    if (n.id === selectedModule) {
      ctx.lineWidth = 3;
      ctx.strokeStyle = "#ffffff";
      ctx.stroke();
    }
    ctx.font = "11px ui-monospace, monospace";
    ctx.fillStyle = "#e6ecff";
    ctx.textAlign = "center";
    ctx.fillText(n.shortName, n.x, n.y + n.r + 13);
  }
  ctx.restore();
}

function setupCanvasEvents() {
  const canvas = document.getElementById("graph-canvas");
  const toWorld = (clientX, clientY) => {
    const r = canvas.getBoundingClientRect();
    return {
      x: (clientX - r.left - r.width / 2 - cam.x) / cam.scale,
      y: (clientY - r.top - r.height / 2 - cam.y) / cam.scale
    };
  };
  canvas.addEventListener("mousedown", ev => {
    const w = toWorld(ev.clientX, ev.clientY);
    lastMouse = { x: ev.clientX, y: ev.clientY };
    const hit = nodes.find(n => Math.hypot(n.x - w.x, n.y - w.y) <= n.r + 4);
    if (hit) {
      draggingNode = hit;
      renderInspector(hit.id);
      drawGraph();
    } else {
      panning = true;
    }
  });
  window.addEventListener("mousemove", ev => {
    if (draggingNode) {
      const w = toWorld(ev.clientX, ev.clientY);
      draggingNode.x = w.x;
      draggingNode.y = w.y;
      drawGraph();
    } else if (panning) {
      cam.x += ev.clientX - lastMouse.x;
      cam.y += ev.clientY - lastMouse.y;
      lastMouse = { x: ev.clientX, y: ev.clientY };
      drawGraph();
    }
  });
  window.addEventListener("mouseup", () => { draggingNode = null; panning = false; });
  canvas.addEventListener("wheel", ev => {
    ev.preventDefault();
    const factor = ev.deltaY < 0 ? 1.12 : 0.89;
    cam.scale = Math.max(0.25, Math.min(3.2, cam.scale * factor));
    drawGraph();
  }, { passive: false });
  document.getElementById("zoom-in").onclick = () => { cam.scale = Math.min(3.2, cam.scale * 1.2); drawGraph(); };
  document.getElementById("zoom-out").onclick = () => { cam.scale = Math.max(0.25, cam.scale * 0.84); drawGraph(); };
  document.getElementById("zoom-reset").onclick = () => { cam = { x: 0, y: 0, scale: 1 }; drawGraph(); };
}

function drawHistogram() {
  const canvas = document.getElementById("cc-hist-canvas");
  if (!canvas) return;
  const rect = canvas.getBoundingClientRect();
  const dpr = window.devicePixelRatio || 1;
  const w = Math.max(260, rect.width || 320);
  const h = Math.max(130, rect.height || 150);
  canvas.width = Math.floor(w * dpr);
  canvas.height = Math.floor(h * dpr);
  const ctx = canvas.getContext("2d");
  ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
  ctx.clearRect(0, 0, w, h);

  const buckets = [
    { label: "1-3", min: 1, max: 3, color: "#34d399", count: 0 },
    { label: "4-6", min: 4, max: 6, color: "#5eead4", count: 0 },
    { label: "7-10", min: 7, max: 10, color: "#60a5fa", count: 0 },
    { label: "11-15", min: 11, max: 15, color: "#fbbf24", count: 0 },
    { label: ">15", min: 16, max: 9999, color: "#fb7185", count: 0 }
  ];
  for (const mod of REPORT.modules) {
    for (const fn of mod.functions) {
      const cc = fn.cyclomatic_complexity;
      const b = buckets.find(x => cc >= x.min && cc <= x.max);
      if (b) b.count += 1;
    }
  }
  const peak = Math.max(1, ...buckets.map(b => b.count));
  const padX = 24;
  const chartW = w - padX * 2;
  const barW = Math.min(46, (chartW / buckets.length) * 0.62);
  const step = chartW / buckets.length;
  const baseH = h - 32;

  ctx.font = "11px ui-monospace, monospace";
  ctx.textAlign = "center";
  buckets.forEach((b, idx) => {
    const cx = padX + step * idx + step / 2;
    const bh = Math.max(4, (b.count / peak) * (h - 58));
    ctx.fillStyle = b.color;
    ctx.fillRect(cx - barW / 2, baseH - bh, barW, bh);
    ctx.fillStyle = "#e6ecff";
    ctx.fillText(String(b.count), cx, baseH - bh - 5);
    ctx.fillStyle = "#93a3c8";
    ctx.fillText(b.label, cx, h - 12);
  });
}

function hydrate() {
  document.getElementById("project-title").textContent = `CodeAtlas — ${REPORT.project_name}`;
  document.getElementById("project-root").textContent = REPORT.root_path;
  renderKPIs();
  renderTables();
  renderSignals();
  drawHistogram();
  buildGraphModel();
  drawGraph();
  if (selectedModule) renderInspector(selectedModule);
}

document.getElementById("search-box").addEventListener("input", ev => {
  filterText = ev.target.value;
  renderTables();
  drawGraph();
});

document.querySelectorAll("#modules-table th[data-key]").forEach(th => {
  th.addEventListener("click", () => {
    const key = th.dataset.key;
    if (sortKey === key) sortAsc = !sortAsc;
    else { sortKey = key; sortAsc = key === "module_name"; }
    renderTables();
  });
});

document.getElementById("copy-mermaid-btn").addEventListener("click", async () => {
  const btn = document.getElementById("copy-mermaid-btn");
  const lines = ["flowchart LR"];
  const idOf = name => "m_" + name.replace(/[^A-Za-z0-9_]/g, "_");
  for (const m of REPORT.modules) {
    lines.push(`    ${idOf(m.module_name)}["${m.module_name} (CC:${m.max_complexity})"]`);
  }
  for (const m of REPORT.modules) {
    for (const dst of m.internal_imports) {
      lines.push(`    ${idOf(m.module_name)} --> ${idOf(dst)}`);
    }
  }
  try {
    await navigator.clipboard.writeText(lines.join("\n"));
    btn.textContent = "Copied!";
    setTimeout(() => { btn.textContent = "Copy Mermaid"; }, 1400);
  } catch {
    btn.textContent = "Clipboard N/A";
    setTimeout(() => { btn.textContent = "Copy Mermaid"; }, 1400);
  }
});

document.getElementById("download-json-btn").addEventListener("click", () => {
  const blob = new Blob([JSON.stringify(REPORT, null, 2)], { type: "application/json" });
  const url = URL.createObjectURL(blob);
  const a = document.createElement("a");
  a.href = url;
  a.download = `${REPORT.project_name || "codeatlas"}-report.json`;
  a.click();
  URL.revokeObjectURL(url);
});

if (LIVE_MODE) {
  const btn = document.getElementById("reanalyze-btn");
  if (btn) {
    btn.addEventListener("click", async () => {
      btn.disabled = true;
      btn.textContent = "Analyzing...";
      try {
        const res = await fetch("/api/report");
        REPORT = await res.json();
        hydrate();
      } finally {
        btn.disabled = false;
        btn.textContent = "Re-analyze";
      }
    });
  }
}

window.addEventListener("resize", () => { drawGraph(); drawHistogram(); });
setupCanvasEvents();
hydrate();
</script>
</body>
</html>
"""


def render_html_report(report: ProjectReport, *, live_mode: bool = False) -> str:
    """Render a self-contained interactive HTML report for `report`."""
    safe_json = json.dumps(report.to_dict()).replace("</", "<\\/")
    reanalyze_btn = (
        '<button class="primary" id="reanalyze-btn">Re-analyze</button>'
        if live_mode
        else ""
    )
    rendered = _HTML_TEMPLATE.replace("__PROJECT_TITLE__", html.escape(report.project_name))
    rendered = rendered.replace("__REANALYZE_BTN__", reanalyze_btn)
    rendered = rendered.replace("__REPORT_JSON__", safe_json)
    rendered = rendered.replace("__LIVE_MODE__", "true" if live_mode else "false")
    return rendered


def create_server(
    root: str | Path,
    *,
    port: int = 8765,
    exclude: tuple[str, ...] = (),
    include_type_checking: bool = False,
) -> ThreadingHTTPServer:
    """Create a local `ThreadingHTTPServer` serving the live CodeAtlas dashboard."""
    target_root = Path(root).resolve()

    class _CodeAtlasHandler(BaseHTTPRequestHandler):
        """HTTP request handler serving dashboard HTML and JSON API."""

        def do_GET(self) -> None:
            """Handle GET `/` and `/api/report` endpoints."""
            if self.path in ("/", "/index.html"):
                report = analyze_project(
                    target_root,
                    exclude=exclude,
                    include_type_checking=include_type_checking,
                )
                payload = render_html_report(report, live_mode=True).encode("utf-8")
                self._send_bytes(payload, "text/html; charset=utf-8")
            elif self.path == "/api/report":
                report = analyze_project(
                    target_root,
                    exclude=exclude,
                    include_type_checking=include_type_checking,
                )
                payload = json.dumps(report.to_dict()).encode("utf-8")
                self._send_bytes(payload, "application/json; charset=utf-8")
            else:
                self.send_error(HTTPStatus.NOT_FOUND, "Not Found")

        def _send_bytes(self, payload: bytes, content_type: str) -> None:
            """Send HTTP 200 response with the given payload and content type."""
            self.send_response(HTTPStatus.OK)
            self.send_header("Content-Type", content_type)
            self.send_header("Content-Length", str(len(payload)))
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            self.wfile.write(payload)

        def log_message(self, format: str, *args: Any) -> None:  # noqa: A002
            """Suppress default stderr request logging."""

    return ThreadingHTTPServer(("127.0.0.1", port), _CodeAtlasHandler)


def serve_report(
    root: str | Path,
    *,
    port: int = 8765,
    open_browser: bool = True,
    exclude: tuple[str, ...] = (),
    include_type_checking: bool = False,
) -> None:
    """Start the local CodeAtlas web server until interrupted."""
    server = create_server(
        root,
        port=port,
        exclude=exclude,
        include_type_checking=include_type_checking,
    )
    actual_port = server.server_address[1]
    url = f"http://127.0.0.1:{actual_port}/"
    print(f"CodeAtlas dashboard running at {url} (Ctrl+C to stop)")
    if open_browser:
        webbrowser.open(url)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nShutting down CodeAtlas server.")
    finally:
        server.server_close()
