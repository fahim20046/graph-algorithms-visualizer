// Draws the graph in SVG and paints one event snapshot onto it.
// Elements are created once per graph and then only re-classed, so CSS transitions
// animate colour changes smoothly between steps.

import { NODE_R, edgeGeometry, hullPath } from './layout.js';
import { state, edgeKey } from './state.js';
import { currentPath } from './tools.js';

const NS = 'http://www.w3.org/2000/svg';
const MARKERS = ['default', 'tree', 'back', 'forward', 'cross', 'active', 'cycle', 'path'];
const CLASS_LABEL = { tree: 'tree', back: 'back', forward: 'forward', cross: 'cross' };

let svg, viewport, hullLayer, edgeLayer, nodeLayer, overlayLayer;
const nodeEls = new Map();
const edgeEls = new Map();
export const view = { x: 0, y: 0, k: 1 };
let hooks = {};

function el(tag, attrs = {}, parent) {
  const node = document.createElementNS(NS, tag);
  for (const [name, value] of Object.entries(attrs)) node.setAttribute(name, value);
  if (parent) parent.appendChild(node);
  return node;
}

export function initRenderer(svgElement, interactionHooks) {
  svg = svgElement;
  hooks = interactionHooks;
  const defs = el('defs', {}, svg);
  for (const name of MARKERS) {
    const marker = el('marker', {
      id: `arrow-${name}`, viewBox: '0 0 10 10', refX: '8', refY: '5',
      markerWidth: '12', markerHeight: '12', orient: 'auto', markerUnits: 'userSpaceOnUse',
    }, defs);
    el('path', { d: 'M0,0 L10,5 L0,10 z', class: `marker marker-${name}` }, marker);
  }
  el('rect', { class: 'canvas-bg', x: '-50000', y: '-50000', width: '100000', height: '100000' }, svg);
  viewport = el('g', { class: 'viewport' }, svg);
  hullLayer = el('g', { class: 'hulls' }, viewport);
  edgeLayer = el('g', { class: 'edges' }, viewport);
  nodeLayer = el('g', { class: 'nodes' }, viewport);
  overlayLayer = el('g', { class: 'overlay' }, viewport);
  return overlayLayer;
}

export function applyView() {
  viewport.setAttribute('transform', `translate(${view.x},${view.y}) scale(${view.k})`);
}

export function screenToWorld(clientX, clientY) {
  const rect = svg.getBoundingClientRect();
  return { x: (clientX - rect.left - view.x) / view.k, y: (clientY - rect.top - view.y) / view.k };
}

export function fitToScreen() {
  const nodes = state.graph.nodes;
  const rect = svg.getBoundingClientRect();
  if (nodes.length === 0 || rect.width === 0) return;
  const xs = nodes.map((n) => n.x), ys = nodes.map((n) => n.y);
  const pad = 80;
  const minX = Math.min(...xs) - pad, maxX = Math.max(...xs) + pad;
  const minY = Math.min(...ys) - pad - 40, maxY = Math.max(...ys) + pad;
  const k = Math.min(rect.width / (maxX - minX), rect.height / (maxY - minY), 1.8);
  view.k = k;
  view.x = (rect.width - (maxX - minX) * k) / 2 - minX * k;
  view.y = (rect.height - (maxY - minY) * k) / 2 - minY * k;
  applyView();
}

// ---------- building ----------

export function buildGraph() {
  edgeLayer.replaceChildren();
  nodeLayer.replaceChildren();
  hullLayer.replaceChildren();
  nodeEls.clear();
  edgeEls.clear();

  for (const { u, v } of state.graph.edges) {
    const g = el('g', { class: 'edge', 'data-key': edgeKey(u, v) }, edgeLayer);
    const hit = el('path', { class: 'edge-hit' }, g);
    const line = el('path', { class: 'edge-line' }, g);
    const flow = el('path', { class: 'edge-flow', pathLength: '100' }, g);
    const label = el('text', { class: 'edge-label', 'text-anchor': 'middle' }, g);
    g.addEventListener('pointerdown', (evt) => { evt.stopPropagation(); hooks.edgeClick?.(edgeKey(u, v), evt); });
    edgeEls.set(edgeKey(u, v), { g, hit, line, flow, label, u, v });
  }

  for (const node of state.graph.nodes) {
    const g = el('g', { class: 'node white', 'data-id': node.id, tabindex: '-1' }, nodeLayer);
    el('circle', { class: 'node-ring', r: NODE_R + 7 }, g);
    el('circle', { class: 'node-body', r: NODE_R }, g);
    const label = el('text', { class: 'node-label', 'text-anchor': 'middle', dy: '0.35em' }, g);
    label.textContent = node.id;
    const badge = el('text', { class: 'node-badge', 'text-anchor': 'middle', y: NODE_R + 17 }, g);
    const flag = el('g', { class: 'start-flag', transform: `translate(${NODE_R * 0.55},${-NODE_R - 14})` }, g);
    el('line', { x1: 0, y1: 0, x2: 0, y2: 18 }, flag);
    el('path', { d: 'M0,0 L13,4.5 L0,9 Z' }, flag);
    g.addEventListener('pointerdown', (evt) => { evt.stopPropagation(); hooks.nodeDown?.(node.id, evt); });
    nodeEls.set(node.id, { g, badge, node });
  }
  updateGeometry();
}

// The orientation of drawn edges: in Kosaraju pass 2 we draw G^T (reversed).
function drawnEnds(edge, reversed) {
  return reversed ? [edge.v, edge.u] : [edge.u, edge.v];
}

let reversedView = false;

export function updateGeometry() {
  const byId = new Map(state.graph.nodes.map((n) => [n.id, n]));
  for (const { g, node } of nodeEls.values()) g.setAttribute('transform', `translate(${node.x},${node.y})`);
  const keys = new Set(edgeEls.keys());
  for (const edge of edgeEls.values()) {
    const [from, to] = drawnEnds(edge, reversedView);
    const a = byId.get(from), b = byId.get(to);
    const curved = state.graph.directed && from !== to && keys.has(edgeKey(edge.v, edge.u));
    const geom = edgeGeometry(a, b, { curved, arrow: state.graph.directed });
    for (const path of [edge.hit, edge.line, edge.flow]) path.setAttribute('d', geom.d);
    edge.label.setAttribute('x', geom.mid.x);
    edge.label.setAttribute('y', geom.mid.y - 6);
  }
}

// ---------- painting a snapshot ----------

function classLookup(snapshot, directed) {
  const map = new Map();
  for (const { u, v, cls } of snapshot?.edge_classes || []) {
    map.set(edgeKey(u, v), cls);
    if (!directed) map.set(edgeKey(v, u), cls);
  }
  return map;
}

function badgeText(snapshot, id) {
  if (!snapshot) return '';
  if (snapshot.dist) return snapshot.dist[id] === null || snapshot.dist[id] === undefined ? '' : `dist ${snapshot.dist[id]}`;
  if (snapshot.d) {
    const d = snapshot.d[id], f = snapshot.f[id];
    if (d === null || d === undefined) return '';
    return `${d}/${f ?? '–'}`;
  }
  return '';
}

export function paint(snapshot, event, result) {
  const directed = state.graph.directed;
  const isReversed = Boolean(snapshot?.view && snapshot.view.graph === 'GT');
  if (isReversed !== reversedView) {
    reversedView = isReversed;
    updateGeometry();
  }
  svg.classList.toggle('reversed', isReversed);

  const current = snapshot?.status?.current ?? null;
  const start = result ? result.start : state.start;
  for (const [id, { g, badge }] of nodeEls) {
    const colour = (snapshot?.color?.[id] || 'WHITE').toLowerCase();
    g.setAttribute('class', `node ${colour}`);
    g.classList.toggle('current', id === current);
    g.classList.toggle('start', id === start);
    g.classList.toggle('selected', state.selected?.type === 'node' && state.selected.id === id);
    badge.textContent = badgeText(snapshot, id);
  }

  const classes = classLookup(snapshot, directed);
  const cycle = snapshot?.cycle || [];
  const cycleKeys = new Set();
  for (let i = 0; i + 1 < cycle.length; i++) cycleKeys.add(edgeKey(cycle[i], cycle[i + 1]));
  const active = event && (event.kind === 'examine_edge' || event.kind === 'classify_edge') ? event.data : null;

  for (const [key, edge] of edgeEls) {
    const [from, to] = drawnEnds(edge, reversedView);
    const drawnKey = edgeKey(from, to);
    const cls = classes.get(drawnKey) || '';
    const isActive = Boolean(active) && (drawnKey === edgeKey(active.u, active.v) ||
      (!directed && drawnKey === edgeKey(active.v, active.u)));
    const inCycle = cycleKeys.has(key) || (!directed && cycleKeys.has(edgeKey(edge.v, edge.u)));
    edge.g.setAttribute('class', `edge ${cls}`);
    edge.g.classList.toggle('cycle', inCycle);
    edge.g.classList.toggle('selected', state.selected?.type === 'edge' && state.selected.id === key);
    edge.label.textContent = inCycle ? 'cycle' : CLASS_LABEL[cls] || 'edge';
    if (isActive) {
      edge.g.classList.add('active');
      // Restart the travelling-highlight animation for each new examined edge.
      edge.flow.style.animation = 'none';
      void edge.flow.getBoundingClientRect();
      edge.flow.style.animation = '';
    }
    if (directed) {
      const marker = isActive ? 'active' : inCycle ? 'cycle' : cls || 'default';
      edge.line.setAttribute('marker-end', `url(#arrow-${marker})`);
    } else {
      edge.line.removeAttribute('marker-end');
    }
  }
  paintHulls(snapshot?.sccs || []);
  paintPath(currentPath(), directed);
}

// BFS shortest path chosen by clicking a node: drawn on top of the current step.
function paintPath(path, directed) {
  const onPath = new Set(path || []);
  const keys = new Set();
  for (let i = 0; path && i + 1 < path.length; i++) {
    keys.add(edgeKey(path[i], path[i + 1]));
    if (!directed) keys.add(edgeKey(path[i + 1], path[i]));
  }
  for (const [id, { g }] of nodeEls) {
    g.classList.toggle('on-path', onPath.has(id));
    g.classList.toggle('path-end', Boolean(path) && id === path[path.length - 1]);
  }
  for (const [key, edge] of edgeEls) {
    const hit = keys.has(key);
    edge.g.classList.toggle('on-path', hit);
    if (hit && directed) edge.line.setAttribute('marker-end', 'url(#arrow-path)');
  }
}

function paintHulls(sccs) {
  hullLayer.replaceChildren();
  const byId = new Map(state.graph.nodes.map((n) => [n.id, n]));
  sccs.forEach((members, i) => {
    const points = members.map((id) => byId.get(id)).filter(Boolean);
    el('path', { class: `hull hull-${i % 7}`, d: hullPath(points) }, hullLayer);
  });
}

export function nodeElement(id) {
  return nodeEls.get(id)?.g;
}
