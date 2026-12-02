// Canvas interactions shared by view and edit mode: zoom (wheel), pan (drag the
// background), drag nodes, Alt+click to choose the start node, and selection.

import { view, applyView, screenToWorld, updateGeometry } from './renderer.js';
import { state } from './state.js';

let callbacks = {};

export function createHooks(cb) {
  callbacks = cb;
  return { nodeDown, edgeClick: (key, evt) => callbacks.edgeClick?.(key, evt) };
}

export function attachViewControls(svg) {
  svg.addEventListener('wheel', (evt) => {
    evt.preventDefault();
    const rect = svg.getBoundingClientRect();
    const mx = evt.clientX - rect.left, my = evt.clientY - rect.top;
    const factor = Math.exp(-evt.deltaY * 0.0015);
    const k = Math.min(4, Math.max(0.2, view.k * factor));
    // Keep the point under the cursor fixed while zooming.
    view.x = mx - ((mx - view.x) * k) / view.k;
    view.y = my - ((my - view.y) * k) / view.k;
    view.k = k;
    applyView();
  }, { passive: false });

  svg.addEventListener('pointerdown', (evt) => {
    if (evt.button !== 0) return;
    callbacks.backgroundClick?.(evt);
    const startX = evt.clientX, startY = evt.clientY;
    const originX = view.x, originY = view.y;
    svg.setPointerCapture(evt.pointerId);
    svg.classList.add('panning');
    const move = (e) => {
      view.x = originX + (e.clientX - startX);
      view.y = originY + (e.clientY - startY);
      applyView();
    };
    const up = () => {
      svg.classList.remove('panning');
      svg.removeEventListener('pointermove', move);
      svg.removeEventListener('pointerup', up);
    };
    svg.addEventListener('pointermove', move);
    svg.addEventListener('pointerup', up);
  });

  svg.addEventListener('dblclick', (evt) => {
    if (evt.target.closest('.node, .edge')) return;
    callbacks.backgroundDblClick?.(screenToWorld(evt.clientX, evt.clientY));
  });
}

function nodeDown(id, evt) {
  if (evt.button !== 0) return;
  if (evt.altKey) {
    callbacks.setStart?.(id);
    return;
  }
  if (callbacks.nodeDownEdit?.(id, evt)) return; // edit mode took over (Shift-drag edge)

  const node = state.graph.nodes.find((n) => n.id === id);
  const target = evt.currentTarget;
  const begin = screenToWorld(evt.clientX, evt.clientY);
  const offsetX = node.x - begin.x, offsetY = node.y - begin.y;
  let moved = false;
  target.setPointerCapture(evt.pointerId);
  target.classList.add('dragging');

  const move = (e) => {
    const p = screenToWorld(e.clientX, e.clientY);
    if (!moved && Math.hypot(p.x - begin.x, p.y - begin.y) < 3) return;
    moved = true;
    node.x = Math.round(p.x + offsetX);
    node.y = Math.round(p.y + offsetY);
    updateGeometry();
  };
  const up = () => {
    target.classList.remove('dragging');
    target.removeEventListener('pointermove', move);
    target.removeEventListener('pointerup', up);
    if (moved) callbacks.positionsChanged?.();
    else callbacks.nodeClick?.(id, evt);
  };
  target.addEventListener('pointermove', move);
  target.addEventListener('pointerup', up);
}
