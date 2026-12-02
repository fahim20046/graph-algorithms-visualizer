// Transport bar: reset / prev / play / next / end, the timeline scrubber with
// coloured ticks, the step counter and the speed slider. Moving to step k simply
// selects snapshot k; nothing is recomputed in the browser.

import { state, notify } from './state.js';

const $ = (id) => document.getElementById(id);
const BASE_DELAY_MS = 900;
let timer = null;

const TICK_COLOUR = {
  start_tree: 'var(--accent)', discover: 'var(--c-tree)', finish: 'var(--muted)',
  enqueue: 'var(--c-forward)', dequeue: 'var(--c-forward)', push_call: 'var(--c-tree)',
  pop_call: 'var(--muted)', examine_edge: 'var(--c-active)', set_distance: 'var(--c-tree)',
  emit_order: 'var(--c-forward)', scc_found: 'var(--c-cross)', cycle_found: 'var(--c-back)',
  phase: 'var(--text)',
};

function eventCount() {
  return state.result ? state.result.events.length : 0;
}

export function goTo(index) {
  const n = eventCount();
  if (n === 0) return;
  state.step = Math.max(0, Math.min(n - 1, index));
  if (state.step === n - 1) pause();
  notify('step');
}

export const next = () => goTo(state.step + 1);
export const prev = () => goTo(state.step - 1);
export const reset = () => { pause(); goTo(0); };
export const end = () => { pause(); goTo(eventCount() - 1); };

function schedule() {
  clearTimeout(timer);
  timer = setTimeout(() => {
    if (!state.playing) return;
    if (state.step >= eventCount() - 1) {
      pause();
      return;
    }
    goTo(state.step + 1);
    schedule();
  }, BASE_DELAY_MS / state.speed);
}

export function play() {
  if (eventCount() === 0) return;
  if (state.step >= eventCount() - 1) state.step = 0; // replay from the start
  state.playing = true;
  notify('step');
  schedule();
}

export function pause() {
  state.playing = false;
  clearTimeout(timer);
}

export function togglePlay() {
  if (state.playing) {
    pause();
    notify('step');
  } else {
    play();
  }
}

export function initPlayer() {
  $('btn-reset').addEventListener('click', reset);
  $('btn-prev').addEventListener('click', () => { pause(); prev(); });
  $('btn-play').addEventListener('click', togglePlay);
  $('btn-next').addEventListener('click', () => { pause(); next(); });
  $('btn-end').addEventListener('click', end);
  $('scrubber').addEventListener('input', (evt) => { pause(); goTo(Number(evt.target.value)); });
  $('speed').addEventListener('input', (evt) => {
    // The slider is logarithmic: -2..2 maps to 0.25x..4x.
    state.speed = 2 ** Number(evt.target.value);
    $('speed-label').textContent = `${state.speed.toFixed(2)}×`;
    if (state.playing) schedule();
  });
}

export function renderTicks() {
  const ticks = $('ticks');
  const events = state.result ? state.result.events : [];
  const n = events.length;
  ticks.innerHTML = events.map((e, i) => {
    const colour = e.kind === 'classify_edge' ? `var(--c-${e.data.cls})` : TICK_COLOUR[e.kind] || 'var(--muted)';
    const left = n > 1 ? (100 * i) / (n - 1) : 0;
    const tall = ['start_tree', 'phase', 'scc_found', 'cycle_found'].includes(e.kind) ? ' tall' : '';
    return `<span class="tick${tall}" style="left:${left}%;background:${colour}" title="${e.kind}"></span>`;
  }).join('');
}

export function renderTransport() {
  const n = eventCount();
  const scrubber = $('scrubber');
  scrubber.max = Math.max(n - 1, 0);
  scrubber.value = state.step;
  scrubber.disabled = n === 0;
  $('step-counter').textContent = n ? `step ${state.step + 1} / ${n}` : 'step 0 / 0';
  $('btn-play').textContent = state.playing ? '⏸' : '▶';
  $('btn-play').setAttribute('aria-label', state.playing ? 'Pause' : 'Play');
  for (const id of ['btn-reset', 'btn-prev', 'btn-play', 'btn-next', 'btn-end']) $(id).disabled = n === 0;
}
