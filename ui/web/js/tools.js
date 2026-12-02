// Extra tools: random graph dialog, list-vs-matrix speed chart, BFS shortest path.
// As everywhere else, Python does the work (generation, benchmark, paths);
// this file only collects options and draws what comes back.

import { randomGraph, runBenchmark } from './api.js';
import { state, notify } from './state.js';

const $ = (id) => document.getElementById(id);
const esc = (s) => String(s).replace(/[&<>"]/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' })[c]);
const fmt = (n) => Number(n).toLocaleString('en-US');
let ctx = { loadText: async () => {}, toast: () => {} };

export function initTools(context) {
  ctx = context;
  $('random-btn').addEventListener('click', openRandom);
  $('bench-btn').addEventListener('click', openBench);
  $('random-form').addEventListener('submit', (evt) => { evt.preventDefault(); generate(); });
  $('bench-form').addEventListener('submit', (evt) => { evt.preventDefault(); bench(); });
  for (const id of ['random-overlay', 'bench-overlay']) {
    $(id).addEventListener('click', (evt) => { if (evt.target.id === id || evt.target.closest('[data-close]')) close(id); });
  }
  $('rnd-directed').addEventListener('change', syncDagBox);
}

export function closeDialogs() {
  close('random-overlay');
  close('bench-overlay');
}

function close(id) {
  $(id).hidden = true;
}

// ---------- random graph ----------

function syncDagBox() {
  const directed = $('rnd-directed').checked;
  $('rnd-dag').disabled = !directed;
  if (!directed) $('rnd-dag').checked = false;
}

function openRandom() {
  $('rnd-directed').checked = state.graph.directed;
  syncDagBox();
  $('random-overlay').hidden = false;
  $('rnd-n').focus();
}

async function generate() {
  const seedText = $('rnd-seed').value.trim();
  const options = {
    n: Number($('rnd-n').value), m: Number($('rnd-m').value),
    directed: $('rnd-directed').checked, connected: $('rnd-connected').checked,
    dag: $('rnd-dag').checked, seed: seedText === '' ? null : Number(seedText),
  };
  try {
    const result = await randomGraph(options);
    if (!result.ok) { ctx.toast(result.error, 'error'); return; }
    close('random-overlay');
    await ctx.loadText(result.text, result.name);
    ctx.toast(`Random graph: ${result.V} vertices, ${result.E} edges. Choose an algorithm and press Run.`);
  } catch (err) {
    ctx.toast(`Could not reach the local server: ${err.message}`, 'error');
  }
}

// ---------- speed chart ----------

function openBench() {
  $('bench-algo').value = state.algo;
  $('bench-overlay').hidden = false;
  $('bench-run').focus();
}

async function bench() {
  const button = $('bench-run');
  button.disabled = true;
  button.textContent = 'Measuring…';
  try {
    const result = await runBenchmark({
      algo: $('bench-algo').value, edges_per_vertex: Number($('bench-density').value),
      directed: $('bench-directed').checked,
    });
    if (!result.ok) { ctx.toast(result.error, 'error'); return; }
    renderBench(result);
  } catch (err) {
    ctx.toast(`Could not reach the local server: ${err.message}`, 'error');
  } finally {
    button.disabled = false;
    button.textContent = 'Run benchmark';
  }
}

function renderBench(result) {
  const rows = result.rows;
  const last = rows[rows.length - 1];
  $('bench-summary').innerHTML = `${esc(result.algo_name)} on random ${result.directed ? 'directed' : 'undirected'}
    graphs with about ${result.edges_per_vertex} edges per vertex. At <b>V = ${last.V}</b> the list made
    <b>${fmt(last.list_checks)}</b> edge checks and the matrix <b>${fmt(last.matrix_checks)}</b>:
    <b>${last.ratio}× more</b>. Same algorithm, same graph, same answer — only <code>neighbors(u)</code> differs.`;
  $('bench-chart').innerHTML = chartSvg(rows);
  wireTooltip(rows);
  $('bench-table').innerHTML = `<thead><tr><th>V</th><th>E</th><th>list checks</th><th>matrix checks</th>
    <th>matrix ÷ list</th><th>list ms</th><th>matrix ms</th></tr></thead><tbody>${rows.map((r) => `<tr>
    <td>${r.V}</td><td>${r.E}</td><td>${fmt(r.list_checks)}</td><td>${fmt(r.matrix_checks)}</td>
    <td>${r.ratio ?? '–'}×</td><td>${r.list_ms}</td><td>${r.matrix_ms}</td></tr>`).join('')}</tbody>`;
  $('bench-results').hidden = false;
}

const W = 560, H = 270, PAD = { l: 62, r: 92, t: 14, b: 38 };

function niceMax(value) {
  const power = 10 ** Math.floor(Math.log10(Math.max(1, value)));
  for (const step of [1, 2, 2.5, 5, 10]) if (step * power >= value) return step * power;
  return 10 * power;
}

function shortNum(n) {
  if (n >= 1e6) return `${n / 1e6}M`;
  if (n >= 1e3) return `${n / 1e3}k`;
  return String(n);
}

function chartSvg(rows) {
  const maxX = rows[rows.length - 1].V;
  const maxY = niceMax(Math.max(...rows.map((r) => r.matrix_checks)));
  const x = (v) => PAD.l + (v / maxX) * (W - PAD.l - PAD.r);
  const y = (v) => H - PAD.b - (v / maxY) * (H - PAD.t - PAD.b);
  const grid = [0, 0.25, 0.5, 0.75, 1].map((f) => {
    const value = maxY * f;
    return `<line class="grid" x1="${PAD.l}" x2="${W - PAD.r}" y1="${y(value)}" y2="${y(value)}"/>
      <text class="tick" x="${PAD.l - 8}" y="${y(value) + 4}" text-anchor="end">${shortNum(value)}</text>`;
  }).join('');
  let lastTick = -Infinity; // skip a label that would collide with the previous one
  const xTicks = rows.map((r) => {
    if (x(r.V) - lastTick < 26) return '';
    lastTick = x(r.V);
    return `<text class="tick" x="${x(r.V)}" y="${H - PAD.b + 16}" text-anchor="middle">${r.V}</text>`;
  }).join('');
  const series = [['matrix', 'Matrix ≈ V²'], ['list', 'List ≈ V + E']].map(([key, name]) => {
    const pts = rows.map((r) => [x(r.V), y(r[`${key}_checks`])]);
    const end = pts[pts.length - 1];
    return `<polyline class="series s-${key}" points="${pts.map((p) => p.join(',')).join(' ')}"/>
      ${pts.map((p) => `<circle class="dot s-${key}" cx="${p[0]}" cy="${p[1]}" r="4"/>`).join('')}
      <text class="series-label" x="${end[0] + 10}" y="${end[1] + 4}">${name}</text>`;
  }).join('');
  const hits = rows.map((r, i) => {
    const left = i === 0 ? PAD.l : (x(rows[i - 1].V) + x(r.V)) / 2;
    const right = i === rows.length - 1 ? W - PAD.r : (x(r.V) + x(rows[i + 1].V)) / 2;
    return `<rect class="hit" data-i="${i}" x="${left}" y="${PAD.t}" width="${right - left}" height="${H - PAD.t - PAD.b}"/>`;
  }).join('');
  return `<svg viewBox="0 0 ${W} ${H}" role="img" aria-label="Edge checks against number of vertices for list and matrix">
    ${grid}${xTicks}
    <text class="axis-title" x="${(PAD.l + W - PAD.r) / 2}" y="${H - 4}" text-anchor="middle">vertices (V)</text>
    <text class="axis-title" transform="translate(14 ${(H - PAD.b) / 2}) rotate(-90)" text-anchor="middle">edge checks</text>
    <line class="crosshair" id="bench-cross" y1="${PAD.t}" y2="${H - PAD.b}" visibility="hidden"/>
    ${series}${hits}</svg>`;
}

function wireTooltip(rows) {
  const box = $('bench-chart');
  const tip = $('bench-tip');
  const cross = box.querySelector('#bench-cross');
  box.querySelectorAll('.hit').forEach((hit) => {
    hit.addEventListener('pointerenter', () => {
      const r = rows[Number(hit.dataset.i)];
      const cx = Number(box.querySelectorAll('.dot.s-list')[hit.dataset.i].getAttribute('cx'));
      cross.setAttribute('x1', cx);
      cross.setAttribute('x2', cx);
      cross.setAttribute('visibility', 'visible');
      tip.innerHTML = `<b>V = ${r.V}, E = ${r.E}</b><br><i class="sw s-list"></i>List ${fmt(r.list_checks)}
        <br><i class="sw s-matrix"></i>Matrix ${fmt(r.matrix_checks)}<br><span class="muted">${r.ratio}× more with the matrix</span>`;
      tip.hidden = false;
      const scale = box.getBoundingClientRect().width / W;
      tip.style.left = `${Math.min(cx * scale + 12, box.clientWidth - 170)}px`;
    });
  });
  box.addEventListener('pointerleave', () => { tip.hidden = true; cross.setAttribute('visibility', 'hidden'); });
}

// ---------- BFS shortest path ----------

export function bfsPaths() {
  return state.result?.algo === 'bfs' ? state.result.summary.paths : null;
}

export function currentPath() {
  const paths = bfsPaths();
  return paths && state.pathTarget ? paths[state.pathTarget] : null;
}

// Clicking a node after a BFS run shows the shortest path to it. Returns true if handled.
export function showPathTo(id) {
  const paths = bfsPaths();
  if (!paths || state.mode === 'edit' || !(id in paths)) return false;
  state.pathTarget = state.pathTarget === id ? null : id;
  notify('ui');
  if (!state.pathTarget) return true;
  const path = paths[id];
  const arrow = state.result.directed ? ' → ' : ' – ';
  if (!path) ctx.toast(`${id} cannot be reached from ${state.result.start}, so there is no path.`, 'warn');
  else if (path.length === 1) ctx.toast(`${id} is the start vertex: distance 0.`);
  else ctx.toast(`Shortest path ${path.join(arrow)} (${path.length - 1} edge${path.length === 2 ? '' : 's'}).`);
  return true;
}
