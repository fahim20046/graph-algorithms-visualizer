// The right-hand panel: Step, Data, Structure and Results tabs.
// Everything shown here comes straight from the backend's event snapshots.

import { state, currentEvent, currentSnapshot } from './state.js';
import { showPathTo } from './tools.js';

// One delegated listener: rows of the shortest-path table pick the highlighted path.
document.getElementById('results').addEventListener('click', (evt) => {
  const row = evt.target.closest('tr[data-path]');
  if (row) showPathTo(row.dataset.path);
});

const $ = (id) => document.getElementById(id);
const esc = (s) => String(s).replace(/[&<>"]/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' })[c]);
const dash = (v) => (v === null || v === undefined ? '–' : esc(v));
let previousBoxes = [];

export function renderPanels() {
  const result = state.result;
  const event = currentEvent();
  const snap = currentSnapshot();
  renderStep(result, event, snap);
  renderData(result, snap);
  renderStructure(result, event, snap);
  renderResults(result);
}

function emptyMessage() {
  if (state.stale) return 'Settings changed since the last run. Press <b>Run</b> (R) to see fresh results.';
  if (state.graph.nodes.length === 0) return 'Load a sample graph or create one to get started.';
  return 'Choose an algorithm and press <b>Run</b> (R).';
}

function renderStep(result, event, snap) {
  $('explain').innerHTML = event ? esc(event.explain) : emptyMessage();
  $('explain').classList.toggle('muted', !event);
  $('event-kind').textContent = event ? event.kind.replace('_', ' ') : '';

  const lines = result ? result.pseudocode : [];
  $('pseudo').innerHTML = lines.map((line) =>
    `<li class="${event && event.pseudo_line === line.id ? 'active' : ''}">${esc(line.text)}</li>`).join('');
  $('pseudo').querySelector('.active')?.scrollIntoView({ block: 'nearest' });

  const isBfs = result?.algo === 'bfs';
  const items = (isBfs ? snap?.queue : snap?.stack) || [];
  $('ds-title').textContent = isBfs ? 'Queue (front → back)' : 'Call stack (bottom → top)';
  const boxes = items.map((item, i) => {
    const fresh = !previousBoxes.includes(item);
    const end = isBfs ? (i === 0 ? 'front' : i === items.length - 1 ? 'back' : '') : i === items.length - 1 ? 'top' : '';
    return `<div class="box${fresh ? ' enter' : ''}">${esc(item)}${end ? `<small>${end}</small>` : ''}</div>`;
  });
  $('ds-boxes').innerHTML = boxes.join('') || '<span class="muted">empty</span>';
  $('ds-boxes').classList.toggle('stack', !isBfs);
  previousBoxes = items;
}

function renderData(result, snap) {
  if (!result) {
    $('order-chips').innerHTML = '<span class="muted">No run yet.</span>';
    $('vertex-table').innerHTML = '';
    $('checks').innerHTML = '';
    return;
  }
  const order = snap?.order || [];
  $('order-chips').innerHTML = order.map((v, i) => `<span class="chip"><small>${i + 1}</small>${esc(v)}</span>`).join('')
    || '<span class="muted">nothing visited yet</span>';

  const usesDist = result.algo === 'bfs';
  const head = usesDist ? '<th>vertex</th><th>colour</th><th>dist</th><th>parent</th>'
    : '<th>vertex</th><th>colour</th><th>d</th><th>f</th><th>parent</th>';
  const rows = result.vertices.map((v) => {
    const colour = snap?.color?.[v] || 'WHITE';
    const cells = usesDist ? `<td>${dash(snap?.dist?.[v])}</td>`
      : `<td>${dash(snap?.d?.[v])}</td><td>${dash(snap?.f?.[v])}</td>`;
    const current = snap?.status?.current === v ? ' class="current"' : '';
    return `<tr${current}><td><b>${esc(v)}</b></td><td><span class="dot ${colour.toLowerCase()}"></span>${colour}</td>${cells}<td>${dash(snap?.parent?.[v])}</td></tr>`;
  });
  $('vertex-table').innerHTML = `<thead><tr>${head}</tr></thead><tbody>${rows.join('')}</tbody>`;

  const { V, E, edge_checks: total } = result.stats;
  const now = snap?.checks ?? 0;
  const formula = result.repr === 'list'
    ? `Adjacency list: neighbors(u) costs deg(u) checks → O(V + E). Here V + E = ${V + E}.`
    : `Adjacency matrix: neighbors(u) scans a whole row of V cells → O(V²). Here V² = ${V * V}.`;
  $('checks').innerHTML = `<div class="big-number">${now}<small> / ${total} edge checks</small></div>
    <div class="bar"><span style="width:${total ? (100 * now) / total : 0}%"></span></div>
    <p>${formula}</p><p class="muted">Switch the representation and re-run to compare the same algorithm's cost.</p>`;
}

function renderStructure(result, event, snap) {
  if (!result) {
    $('adj-list').innerHTML = '<span class="muted">Run an algorithm to see the adjacency structures.</span>';
    $('adj-matrix').innerHTML = '';
    return;
  }
  const reversed = snap?.view?.graph === 'GT';
  const list = reversed ? result.structure.reversed_list : result.structure.list;
  const matrix = reversed ? result.structure.reversed_matrix : result.structure.matrix;
  const labels = result.structure.vertices;
  const edge = event && (event.kind === 'examine_edge' || event.kind === 'classify_edge') ? event.data : null;
  const row = edge ? edge.u : snap?.status?.current ?? null;

  $('structure-title').textContent = reversed ? 'Showing Gᵀ (pass 2 uses the reversed graph)' : '';
  $('adj-list').innerHTML = labels.map((u) => {
    const neighbours = list[u] || [];
    const stop = edge && edge.u === u ? neighbours.indexOf(edge.v) : -1;
    const cells = neighbours.map((v, i) =>
      `<span class="cell${i < stop ? ' scanned' : ''}${i === stop ? ' checking' : ''}">${esc(v)}</span>`).join('');
    return `<div class="adj-row${u === row ? ' active' : ''}"><b>${esc(u)}</b><span class="arrow">→</span>${cells || '<span class="muted">∅</span>'}</div>`;
  }).join('');

  const col = edge ? labels.indexOf(edge.v) : -1;
  const header = `<tr><th></th>${labels.map((v) => `<th>${esc(v)}</th>`).join('')}</tr>`;
  const body = labels.map((u, i) => {
    const activeRow = u === row;
    const cells = matrix[i].map((bit, j) => {
      let cls = bit ? 'one' : '';
      if (activeRow && edge && edge.u === u) {
        // The matrix must scan the row left to right: show how far the scan got.
        if (j < col) cls += ' scanned';
        if (j === col) cls += ' checking';
      }
      return `<td class="${cls}">${bit}</td>`;
    }).join('');
    return `<tr class="${activeRow ? 'active' : ''}"><th>${esc(u)}</th>${cells}</tr>`;
  }).join('');
  $('adj-matrix').innerHTML = `<table class="matrix">${header}${body}</table>`;
  if (!$('tab-structure').hidden) $('adj-matrix').querySelector('tr.active')?.scrollIntoView({ block: 'nearest' });
}

const CLASS_INFO = {
  tree: 'reaches a new (WHITE) vertex',
  back: 'to a GREY ancestor → cycle',
  forward: 'to a finished descendant',
  cross: 'to a finished, unrelated vertex',
};

function renderResults(result) {
  const box = $('results');
  if (!result) {
    box.innerHTML = `<p class="muted">${emptyMessage()}</p>`;
    return;
  }
  const s = result.summary;
  const arrow = result.directed ? '→' : '–';
  const parts = [`<p class="meta">${esc(result.algo_name)} · start <b>${esc(result.start ?? '–')}</b> · ${result.repr} · scope <b>${result.scope}</b></p>`];

  if (s.order) parts.push(section('Visit order', s.order.map((v) => `<span class="chip">${esc(v)}</span>`).join(' ')));
  const classes = s.pass1_edge_classes || s.edge_classes || {};
  const groups = Object.entries(classes).map(([cls, edges]) => `
    <div class="edge-group ${cls}"><div class="edge-group-head"><svg width="34" height="10"><line x1="2" y1="5" x2="32" y2="5"/></svg>
      <b>${cls}</b><span class="count">${edges.length}</span><small>${CLASS_INFO[cls] || ''}</small></div>
      <div>${edges.map(([u, v]) => `<span class="chip">${esc(u)}${arrow}${esc(v)}</span>`).join(' ') || '<span class="muted">none</span>'}</div></div>`);
  if (groups.length) parts.push(section(s.pass1_edge_classes ? 'Edge types (pass 1 on G)' : 'Edge types', groups.join('')));

  if (result.algo === 'bfs' && s.paths) parts.push(section(`Shortest paths from ${result.start}`, pathTable(result)));
  if (result.algo === 'topo') {
    parts.push(s.is_dag
      ? section('Topological order', `<ol class="topo-strip">${s.topo.map((v) => `<li>${esc(v)}</li>`).join('')}</ol>`)
      : section('Not a DAG', `<p class="error-text">Topological sort refused. Cycle: <b>${s.cycle.map(esc).join(' → ')}</b> (highlighted on the canvas).</p>`));
  }
  if (result.algo === 'scc') {
    parts.push(section(`Strongly connected components (${s.scc_count})`, s.sccs.map((c, i) =>
      `<span class="scc-chip hull-${i % 7}">{${c.map(esc).join(', ')}}</span>`).join(' ')));
  }
  parts.push(section('Components', componentsHtml(s.components)));
  if (s.note) parts.push(`<p class="muted">${esc(s.note)}</p>`);
  parts.push(`<p class="muted">V = ${result.stats.V}, E = ${result.stats.E}, ${result.stats.edge_checks} edge checks, ${result.stats.events} steps.</p>`);
  box.innerHTML = parts.join('');
}

function pathTable(result) {
  const arrow = result.directed ? ' → ' : ' – ';
  const rows = result.vertices.map((v) => {
    const path = result.summary.paths[v];
    const route = path ? esc(path.join(arrow)) : '<span class="muted">not reachable</span>';
    const dist = path ? path.length - 1 : '–';
    return `<tr data-path="${esc(v)}"${state.pathTarget === v ? ' class="chosen"' : ''}><td><b>${esc(v)}</b></td><td>${dist}</td><td>${route}</td></tr>`;
  }).join('');
  return `<p class="muted">Click a row, or click a node on the canvas, to highlight its shortest path.</p>
    <table class="data-table path-table"><thead><tr><th>to</th><th>edges</th><th>path</th></tr></thead><tbody>${rows}</tbody></table>`;
}

function componentsHtml(c) {
  const sets = (list) => list.map((m) => `<span class="chip">{${m.map(esc).join(', ')}}</span>`).join(' ');
  if (c.kind === 'undirected') {
    return `<p><b class="stat">${c.count}</b> connected component${c.count === 1 ? '' : 's'}</p>${sets(c.components)}`;
  }
  return `<p><b class="stat">${c.weak_count}</b> weakly connected</p>${sets(c.weak_components)}
    <p><b class="stat">${c.scc_count}</b> strongly connected</p>${sets(c.sccs)}
    <p class="muted">${esc(c.note)}</p>`;
}

function section(title, body) {
  return `<section class="result-section"><h3>${esc(title)}</h3>${body}</section>`;
}
