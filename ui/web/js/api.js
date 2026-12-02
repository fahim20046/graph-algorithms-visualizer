// Thin wrappers around the local JSON API. The backend does ALL graph algorithms;
// the browser only draws the graph and replays the event trace it returns.

async function postJSON(path, body) {
  const response = await fetch(path, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(body),
  });
  return response.json();
}

export async function fetchSamples() {
  const response = await fetch('/api/samples');
  const data = await response.json();
  return data.samples || [];
}

export function parseText(text) {
  return postJSON('/api/parse', { text });
}

export function randomGraph(options) {
  return postJSON('/api/random', options);
}

export function runBenchmark(options) {
  return postJSON('/api/benchmark', options);
}

export function runAlgorithm({ text, algo, start, repr, scope }) {
  return postJSON('/api/run', { text, algo, start, repr, scope });
}
