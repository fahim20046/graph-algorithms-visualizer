// Entry point: wires the top bar, canvas, panels, transport and shortcuts together.

import { fetchSamples, parseText, runAlgorithm } from './api.js';
import * as editor from './editor.js';
import { exportJson, exportPng, exportSvg, downloadText } from './export.js';
import { attachViewControls, createHooks } from './interact.js';
import { forceLayout } from './layout.js';
import { renderPanels } from './panels.js';
import * as player from './player.js';
import * as renderer from './renderer.js';
import { initTools, showPathTo, closeDialogs } from './tools.js';
import { state, subscribe, notify, markStale, hasGraph, currentEvent, currentSnapshot, naturalCompare } from './state.js';

const $ = (id) => document.getElementById(id);
const svg = $('canvas');
let samples = [];

// ---------- toasts, theme ----------

export function toast(message, kind = 'info') {
  const item = document.createElement('div');
  item.className = `toast ${kind}`;
  item.setAttribute('role', kind === 'error' ? 'alert' : 'status');
  item.textContent = message;
  $('toasts').appendChild(item);
  setTimeout(() => item.classList.add('leaving'), 4200);
  setTimeout(() => item.remove(), 4600);
}

function setTheme(theme) {
  document.documentElement.dataset.theme = theme;
  try { localStorage.setItem('graph-explorer-theme', theme); } catch { /* storage may be blocked */ }
}

function loadTheme() {
  let theme = 'dark';
  try { theme = localStorage.getItem('graph-explorer-theme') || 'dark'; } catch { /* default */ }
  setTheme(theme);
}

const toggleTheme = () => setTheme(document.documentElement.dataset.theme === 'dark' ? 'light' : 'dark');

// ---------- graph loading ----------

async function loadText(text, name) {
  const parsed = await parseText(text);
  if (!parsed.ok) {
    const e = parsed.parse_error;
    toast(e ? `${name}: line ${e.line}: ${e.message}. ${e.hint}.` : parsed.error, 'error');
    return;
  }
  state.graph = { directed: true, nodes: [], edges: [] };
  state.start = null;
  editor.applyParsed(parsed);
  state.sampleName = name.replace(/\.txt$/, '');
  state.result = null;
  state.stale = false;
  state.step = 0;
  state.selected = null;
  state.mode = 'view';
  state.pathTarget = null;
  parsed.warnings.forEach((w) => toast(w, 'warn'));
  notify('graph');
  editor.syncText();
  requestAnimationFrame(renderer.fitToScreen);
}

function newGraph() {
  state.graph = { directed: true, nodes: [], edges: [] };
  state.start = null;
  state.result = null;
  state.stale = false;
  state.sampleName = 'my-graph';
  state.mode = 'edit';
  notify('graph');
  editor.syncText();
  toast('Edit mode: double-click to add a node, Shift-drag between nodes to add an edge.');
}

// ---------- running ----------

async function run() {
  if (state.running) return;
  if (!hasGraph()) { toast('Load or draw a graph first.', 'warn'); return; }
  player.pause();
  state.running = true;
  notify('ui');
  try {
    const result = await runAlgorithm({
      text: editor.graphToText(state.graph), algo: state.algo, start: state.start,
      repr: state.repr, scope: state.scope,
    });
    if (!result.ok) { toast(result.error, 'error'); return; }
    state.result = result;
    state.pathTarget = null;
    state.stale = false;
    state.step = 0;
    notify('result');
  } catch (err) {
    toast(`Could not reach the local server: ${err.message}`, 'error');
  } finally {
    state.running = false;
    notify('ui');
  }
}

function changeSetting(key, value) {
  if (state[key] === value) return;
  state[key] = value;
  markStale();
  notify('settings');
}

// ---------- rendering ----------

function syncControls() {
  const groups = { 'algo-toggle': state.algo, 'repr-toggle': state.repr, 'scope-toggle': state.scope,
    'dir-toggle': state.graph.directed ? 'directed' : 'undirected' };
  for (const [id, value] of Object.entries(groups)) {
    for (const button of $(id).querySelectorAll('button')) {
      button.setAttribute('aria-pressed', String(button.dataset.value === value));
    }
  }
  const ids = state.graph.nodes.map((n) => n.id).sort(naturalCompare);
  $('start-select').innerHTML = ids.map((id) => `<option${id === state.start ? ' selected' : ''}>${id}</option>`).join('');
  $('start-select').disabled = ids.length === 0;
  $('run-btn').disabled = state.running || !hasGraph();
  $('run-btn').classList.toggle('loading', state.running);
  $('run-btn').classList.toggle('pulse', state.stale);
  $('stale-banner').hidden = !state.stale;
  $('empty-state').hidden = hasGraph() || state.mode === 'edit';
  $('edit-btn').setAttribute('aria-pressed', String(state.mode === 'edit'));
  document.body.classList.toggle('editing', state.mode === 'edit');
  $('scope-toggle').classList.toggle('disabled', state.algo === 'topo' || state.algo === 'scc');
  $('export-json').disabled = !state.result;
}

function redraw(reason) {
  if (reason === 'graph') renderer.buildGraph();
  if (reason === 'positions') renderer.updateGeometry();
  renderer.paint(currentSnapshot(), currentEvent(), state.result);
  renderPanels();
  if (reason === 'result' || reason === 'graph' || reason === 'settings') player.renderTicks();
  player.renderTransport();
  syncControls();
}

// ---------- wiring ----------

function wireSegmented(id, onPick) {
  $(id).addEventListener('click', (evt) => {
    const button = evt.target.closest('button[data-value]');
    if (button) onPick(button.dataset.value);
  });
}

function animateLayout() {
  if (!hasGraph()) return;
  const target = forceLayout(state.graph.nodes, state.graph.edges);
  if (!target) return;
  const from = new Map(state.graph.nodes.map((n) => [n.id, { x: n.x, y: n.y }]));
  const reduce = window.matchMedia('(prefers-reduced-motion: reduce)').matches;
  const duration = reduce ? 0 : 450;
  const began = performance.now();
  const frame = (now) => {
    const t = duration ? Math.min(1, (now - began) / duration) : 1;
    const ease = 1 - (1 - t) ** 3;
    for (const p of target) {
      const node = state.graph.nodes.find((n) => n.id === p.id);
      node.x = Math.round(from.get(p.id).x + (p.x - from.get(p.id).x) * ease);
      node.y = Math.round(from.get(p.id).y + (p.y - from.get(p.id).y) * ease);
    }
    notify('positions');
    if (t < 1) requestAnimationFrame(frame);
    else { editor.syncText(); renderer.fitToScreen(); }
  };
  requestAnimationFrame(frame);
}

function togglePresentation() {
  state.presentation = !state.presentation;
  document.body.classList.toggle('presentation', state.presentation);
  if (state.presentation) state.mode = 'view';
  notify('ui');
  setTimeout(renderer.fitToScreen, 260);
}

function toggleHelp(show = $('help-overlay').hidden) {
  $('help-overlay').hidden = !show;
  if (show) $('help-close').focus();
}

function toggleEdit() {
  state.mode = state.mode === 'edit' ? 'view' : 'edit';
  state.selected = null;
  notify('ui');
  if (state.mode === 'edit') toast('Edit mode: double-click = add node · Shift-drag = add edge · Delete = remove selected.');
}

function toggleDrawer(show = $('text-drawer').hidden) {
  $('text-drawer').hidden = !show;
  if (show) editor.syncText();
}

function exportName() {
  return `${state.sampleName || 'graph'}${state.result ? `-${state.result.algo}` : ''}`;
}

function wireControls() {
  $('sample-select').addEventListener('change', (evt) => {
    const sample = samples.find((s) => s.name === evt.target.value);
    if (sample) loadText(sample.text, sample.name);
    evt.target.value = '';
  });
  $('open-file').addEventListener('click', () => $('file-input').click());
  $('file-input').addEventListener('change', async (evt) => {
    const file = evt.target.files[0];
    if (file) loadText(await file.text(), file.name);
    evt.target.value = '';
  });
  $('new-graph').addEventListener('click', newGraph);
  wireSegmented('dir-toggle', (value) => editor.setDirected(value === 'directed'));
  wireSegmented('algo-toggle', (value) => changeSetting('algo', value));
  wireSegmented('repr-toggle', (value) => changeSetting('repr', value));
  wireSegmented('scope-toggle', (value) => changeSetting('scope', value));
  $('start-select').addEventListener('change', (evt) => changeSetting('start', evt.target.value));
  $('run-btn').addEventListener('click', run);
  $('theme-btn').addEventListener('click', toggleTheme);
  $('help-btn').addEventListener('click', () => toggleHelp(true));
  $('help-close').addEventListener('click', () => toggleHelp(false));
  $('help-overlay').addEventListener('click', (evt) => { if (evt.target.id === 'help-overlay') toggleHelp(false); });
  $('present-btn').addEventListener('click', togglePresentation);
  $('fit-btn').addEventListener('click', renderer.fitToScreen);
  $('layout-btn').addEventListener('click', animateLayout);
  $('edit-btn').addEventListener('click', toggleEdit);
  $('text-btn').addEventListener('click', () => toggleDrawer());
  $('drawer-close').addEventListener('click', () => toggleDrawer(false));
  $('save-text').addEventListener('click', () => downloadText(`${state.sampleName || 'graph'}.txt`, editor.graphToText(state.graph)));
  $('export-svg').addEventListener('click', () => exportSvg(svg, exportName()));
  $('export-png').addEventListener('click', () => exportPng(svg, exportName()).catch(() => toast('PNG export failed.', 'error')));
  $('export-json').addEventListener('click', () => state.result && exportJson(state.result, exportName()));
  document.querySelectorAll('.empty-state [data-sample]').forEach((button) => button.addEventListener('click', () => {
    const sample = samples.find((s) => s.name === button.dataset.sample);
    if (sample) loadText(sample.text, sample.name);
  }));
  document.querySelector('.tabs').addEventListener('click', (evt) => {
    const tab = evt.target.closest('[role="tab"]');
    if (!tab) return;
    document.querySelectorAll('.tabs [role="tab"]').forEach((t) => t.setAttribute('aria-selected', String(t === tab)));
    document.querySelectorAll('.tab-panel').forEach((p) => { p.hidden = p.id !== tab.getAttribute('aria-controls'); });
  });
}

function onKey(evt) {
  if (evt.key === 'Escape') { closeDialogs(); toggleHelp(false); state.selected = null; notify('ui'); return; }
  const typing = evt.target instanceof Element && evt.target.closest('input, textarea, select');
  const dialogOpen = [...document.querySelectorAll('div.overlay')].some((o) => !o.hidden);
  if (typing || dialogOpen || evt.ctrlKey || evt.metaKey || evt.altKey) return;
  const actions = {
    ArrowRight: () => { player.pause(); player.next(); },
    ArrowLeft: () => { player.pause(); player.prev(); },
    ' ': player.togglePlay,
    Home: player.reset,
    End: player.end,
    r: run, t: toggleTheme, f: renderer.fitToScreen, p: togglePresentation, e: toggleEdit,
    '?': () => toggleHelp(),
    Delete: editor.deleteSelected,
    Backspace: editor.deleteSelected,
  };
  const action = actions[evt.key.length === 1 ? evt.key.toLowerCase() : evt.key] || actions[evt.key];
  if (!action) return;
  evt.preventDefault();
  action();
}

async function init() {
  loadTheme();
  const hooks = createHooks({
    setStart: (id) => { changeSetting('start', id); toast(`Start node set to ${id}.`); },
    nodeDownEdit: editor.beginEdgeDrag,
    nodeClick: (id) => { if (!showPathTo(id)) editor.select('node', id); },
    edgeClick: (key) => editor.select('edge', key),
    backgroundClick: () => { if (state.selected) editor.select(null); },
    backgroundDblClick: editor.addNodeAt,
    positionsChanged: () => { editor.syncText(); notify('positions'); },
  });
  const overlay = renderer.initRenderer(svg, hooks);
  attachViewControls(svg);
  editor.initEditor(overlay, { textarea: $('text-editor'), gutter: $('text-gutter'), errorBox: $('text-error') }, toast);
  player.initPlayer();
  wireControls();
  initTools({ loadText, toast });
  document.addEventListener('keydown', onKey);
  window.addEventListener('resize', () => { if (hasGraph()) renderer.fitToScreen(); });
  subscribe(redraw);
  notify('graph');
  try {
    samples = await fetchSamples();
    $('sample-select').innerHTML = '<option value="">Load sample…</option>' +
      samples.map((s) => `<option value="${s.name}">${s.name.replace('.txt', '').replaceAll('_', ' ')}</option>`).join('');
  } catch {
    toast('Could not load samples from the local server.', 'error');
  }
}

init();
