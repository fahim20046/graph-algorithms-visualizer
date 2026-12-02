// Graph editor: add/remove nodes and edges on the canvas, and the edge-list text
// drawer that stays in sync with the canvas. The text format is the ONLY thing
// exchanged with the backend, so graphToText() must produce exactly that format.

import { parseText } from './api.js';
import { circularLayout } from './layout.js';
import { screenToWorld } from './renderer.js';
import { state, notify, markStale, edgeKey, naturalCompare } from './state.js';

const NS = 'http://www.w3.org/2000/svg';
let overlay, textarea, gutter, errorBox, toast;
let debounceTimer = null;
let errorLine = null;

export function graphToText(graph) {
  const lines = ['# Created with Graph Explorer', graph.directed ? 'directed' : 'undirected'];
  for (const node of graph.nodes) lines.push(`node ${node.id} ${Math.round(node.x)} ${Math.round(node.y)}`);
  for (const { u, v } of graph.edges) lines.push(`${u} ${v}`);
  return lines.join('\n') + '\n';
}

// Replace the graph with a parse result, keeping positions of nodes we already know.
export function applyParsed(parsed) {
  const old = new Map(state.graph.nodes.map((n) => [n.id, n]));
  const nodes = parsed.nodes.map((n) => ({
    id: n.id,
    x: n.x ?? old.get(n.id)?.x,
    y: n.y ?? old.get(n.id)?.y,
  }));
  const missing = nodes.filter((n) => n.x === undefined || n.y === undefined);
  if (missing.length === nodes.length) circularLayout(nodes);
  else if (missing.length > 0) circularLayout(missing, 450, 280, 90 + 12 * missing.length);
  state.graph = { directed: parsed.directed, nodes, edges: parsed.edges.map((e) => ({ u: e.u, v: e.v })) };
  if (!nodes.some((n) => n.id === state.start)) state.start = nodes.length ? [...nodes.map((n) => n.id)].sort(naturalCompare)[0] : null;
}

export function initEditor(overlayLayer, elements, showToast) {
  overlay = overlayLayer;
  ({ textarea, gutter, errorBox } = elements);
  toast = showToast;
  textarea.addEventListener('input', () => {
    updateGutter();
    clearTimeout(debounceTimer);
    debounceTimer = setTimeout(parseFromText, 350);
  });
  textarea.addEventListener('scroll', () => { gutter.scrollTop = textarea.scrollTop; });
}

async function parseFromText() {
  const parsed = await parseText(textarea.value);
  if (!parsed.ok) {
    const err = parsed.parse_error;
    errorLine = err ? err.line : null;
    errorBox.textContent = err ? `Line ${err.line}: ${err.message}. ${err.hint}.` : parsed.error;
    errorBox.hidden = false;
    updateGutter();
    return;
  }
  errorLine = null;
  errorBox.hidden = true;
  updateGutter();
  applyParsed(parsed);
  markStale();
  notify('graph');
}

function updateGutter() {
  const count = textarea.value.split('\n').length;
  const rows = [];
  for (let i = 1; i <= count; i++) rows.push(i === errorLine ? `<span class="err">${i}</span>` : String(i));
  gutter.innerHTML = rows.join('<br>');
  gutter.scrollTop = textarea.scrollTop;
}

// Called after every canvas-side change so the drawer shows the same graph.
export function syncText() {
  if (!textarea || document.activeElement === textarea) return;
  textarea.value = graphToText(state.graph);
  errorLine = null;
  errorBox.hidden = true;
  updateGutter();
}

function graphChanged() {
  markStale();
  syncText();
  notify('graph');
}

function nextLabel() {
  const ids = state.graph.nodes.map((n) => n.id);
  if (ids.length > 0 && ids.every((id) => /^\d+$/.test(id))) {
    return String(Math.max(...ids.map(Number)) + 1);
  }
  for (let i = 0; i < 26; i++) {
    const label = String.fromCharCode(65 + i);
    if (!ids.includes(label)) return label;
  }
  let n = 1;
  while (ids.includes(`N${n}`)) n++;
  return `N${n}`;
}

// ---- canvas callbacks (only active in edit mode) ----

export function addNodeAt(point) {
  if (state.mode !== 'edit') return;
  const id = nextLabel();
  state.graph.nodes.push({ id, x: Math.round(point.x), y: Math.round(point.y) });
  if (!state.start) state.start = id;
  state.selected = { type: 'node', id };
  graphChanged();
}

export function addEdge(u, v) {
  const exists = state.graph.edges.some((e) =>
    (e.u === u && e.v === v) || (!state.graph.directed && e.u === v && e.v === u));
  if (exists) {
    toast(`Edge ${u} ${state.graph.directed ? '→' : '–'} ${v} already exists.`);
    return;
  }
  state.graph.edges.push({ u, v });
  state.selected = { type: 'edge', id: edgeKey(u, v) };
  graphChanged();
}

export function deleteSelected() {
  if (state.mode !== 'edit' || !state.selected) return;
  const { type, id } = state.selected;
  if (type === 'node') {
    state.graph.nodes = state.graph.nodes.filter((n) => n.id !== id);
    state.graph.edges = state.graph.edges.filter((e) => e.u !== id && e.v !== id);
    if (state.start === id) state.start = state.graph.nodes[0]?.id ?? null;
  } else {
    state.graph.edges = state.graph.edges.filter((e) => edgeKey(e.u, e.v) !== id);
  }
  state.selected = null;
  graphChanged();
}

export function select(type, id) {
  if (state.mode !== 'edit') return;
  state.selected = type ? { type, id } : null;
  notify('ui');
}

// Shift-drag from a node draws a rubber-band line; releasing on a node adds the edge.
export function beginEdgeDrag(fromId, evt) {
  if (state.mode !== 'edit' || !evt.shiftKey) return false;
  const from = state.graph.nodes.find((n) => n.id === fromId);
  const line = document.createElementNS(NS, 'line');
  line.setAttribute('class', 'rubber-band');
  line.setAttribute('x1', from.x);
  line.setAttribute('y1', from.y);
  line.setAttribute('x2', from.x);
  line.setAttribute('y2', from.y);
  overlay.appendChild(line);

  const move = (e) => {
    const p = screenToWorld(e.clientX, e.clientY);
    line.setAttribute('x2', p.x);
    line.setAttribute('y2', p.y);
  };
  const up = (e) => {
    window.removeEventListener('pointermove', move);
    window.removeEventListener('pointerup', up);
    line.remove();
    const target = document.elementFromPoint(e.clientX, e.clientY)?.closest('.node');
    if (target) addEdge(fromId, target.getAttribute('data-id'));
  };
  window.addEventListener('pointermove', move);
  window.addEventListener('pointerup', up);
  return true;
}

export function setDirected(directed) {
  if (state.graph.directed === directed) return;
  state.graph.directed = directed;
  if (!directed) {
    // A->B and B->A become the same undirected edge: keep only the first.
    const seen = new Set();
    state.graph.edges = state.graph.edges.filter(({ u, v }) => {
      const key = [u, v].sort(naturalCompare).join('|');
      if (seen.has(key)) return false;
      seen.add(key);
      return true;
    });
  }
  graphChanged();
}
