// The single shared application state plus a tiny publish/subscribe helper.
// Modules change `state`, then call `notify(reason)`; main.js decides what to redraw.

export const state = {
  graph: { directed: true, nodes: [], edges: [] }, // nodes: {id, x, y}; edges: {u, v}
  sampleName: null,
  algo: 'dfs',
  start: null,
  repr: 'list',
  scope: 'forest',
  result: null,     // last /api/run response (null when there is none or it is stale)
  stale: false,     // settings changed after a run
  step: 0,          // index into result.events
  playing: false,
  speed: 1,
  running: false,   // a /api/run request is in flight
  mode: 'view',     // 'view' | 'edit'
  selected: null,   // {type: 'node' | 'edge', id}
  tab: 'step',
  presentation: false,
  pathTarget: null, // vertex whose BFS shortest path is highlighted
};

const listeners = new Set();

export function subscribe(listener) {
  listeners.add(listener);
}

// reason: 'graph' (structure changed), 'positions', 'step', 'result', 'settings', 'ui'
export function notify(reason) {
  for (const listener of listeners) listener(reason);
}

export function hasGraph() {
  return state.graph.nodes.length > 0;
}

export function currentEvent() {
  if (!state.result || state.result.events.length === 0) return null;
  return state.result.events[state.step] || null;
}

export function currentSnapshot() {
  const event = currentEvent();
  return event ? event.snapshot : null;
}

// Any change that could invalidate the last run clears it, so the UI never shows
// a result that belongs to different settings ("never show mixed state").
export function markStale() {
  if (state.result) {
    state.result = null;
    state.stale = true;
  }
  state.step = 0;
  state.playing = false;
  state.pathTarget = null;
}

export function edgeKey(u, v) {
  return `${u}->${v}`;
}

// Natural order for display only (numeric labels numerically, then alphabetical),
// matching the backend so the start-node menu reads the same as the CLI.
export function naturalCompare(a, b) {
  const an = /^\d+$/.test(a);
  const bn = /^\d+$/.test(b);
  if (an && bn) return Number(a) - Number(b);
  if (an) return -1;
  if (bn) return 1;
  return a < b ? -1 : a > b ? 1 : 0;
}
