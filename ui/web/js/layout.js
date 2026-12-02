// Positioning helpers only (no graph theory): circular and force-directed layouts,
// edge path geometry, and padded hulls for SCC backgrounds.

export const NODE_R = 22;

export function circularLayout(nodes, cx = 450, cy = 280, radius = 200) {
  const n = nodes.length;
  nodes.forEach((node, i) => {
    const angle = -Math.PI / 2 + (2 * Math.PI * i) / Math.max(n, 1);
    node.x = Math.round(cx + (n === 1 ? 0 : radius * Math.cos(angle)));
    node.y = Math.round(cy + (n === 1 ? 0 : radius * Math.sin(angle)));
  });
}

// Simple Fruchterman–Reingold: edges pull like springs, all nodes repel.
// Deterministic because it starts from the current positions.
export function forceLayout(nodes, edges, width = 900, height = 560, iterations = 300) {
  if (nodes.length < 2) return;
  const k = Math.sqrt((width * height) / nodes.length) * 0.75;
  const pos = new Map(nodes.map((n) => [n.id, { x: n.x, y: n.y, dx: 0, dy: 0 }]));
  let temperature = width / 8;

  for (let it = 0; it < iterations; it++) {
    for (const p of pos.values()) { p.dx = 0; p.dy = 0; }
    const list = [...pos.values()];
    for (let i = 0; i < list.length; i++) {
      for (let j = i + 1; j < list.length; j++) {
        const a = list[i], b = list[j];
        let dx = a.x - b.x, dy = a.y - b.y;
        const dist = Math.max(Math.hypot(dx, dy), 0.01);
        const force = (k * k) / dist;
        dx /= dist; dy /= dist;
        a.dx += dx * force; a.dy += dy * force;
        b.dx -= dx * force; b.dy -= dy * force;
      }
    }
    for (const { u, v } of edges) {
      if (u === v) continue;
      const a = pos.get(u), b = pos.get(v);
      const dx = a.x - b.x, dy = a.y - b.y;
      const dist = Math.max(Math.hypot(dx, dy), 0.01);
      const force = (dist * dist) / k;
      a.dx -= (dx / dist) * force; a.dy -= (dy / dist) * force;
      b.dx += (dx / dist) * force; b.dy += (dy / dist) * force;
    }
    for (const p of pos.values()) {
      // Weak pull to the centre keeps separate components on screen.
      p.dx += (width / 2 - p.x) * 0.02;
      p.dy += (height / 2 - p.y) * 0.02;
      const len = Math.max(Math.hypot(p.dx, p.dy), 0.01);
      p.x += (p.dx / len) * Math.min(len, temperature);
      p.y += (p.dy / len) * Math.min(len, temperature);
    }
    temperature *= 0.985;
  }
  return nodes.map((n) => ({ id: n.id, x: Math.round(pos.get(n.id).x), y: Math.round(pos.get(n.id).y) }));
}

// Path for an edge a -> b. `curved` bends it (used when both a->b and b->a exist),
// `arrow` leaves room for an arrowhead at b.
export function edgeGeometry(a, b, { curved = false, arrow = false } = {}) {
  if (a === b || (a.x === b.x && a.y === b.y && a.id === b.id)) return selfLoop(a);
  const gap = NODE_R + (arrow ? 6 : 0);
  const dx = b.x - a.x, dy = b.y - a.y;
  const len = Math.max(Math.hypot(dx, dy), 0.01);
  const ux = dx / len, uy = dy / len;

  if (!curved) {
    const sx = a.x + ux * NODE_R, sy = a.y + uy * NODE_R;
    const ex = b.x - ux * gap, ey = b.y - uy * gap;
    return { d: `M${sx},${sy} L${ex},${ey}`, mid: { x: (sx + ex) / 2, y: (sy + ey) / 2 } };
  }
  // Bend to the left of the direction of travel; the reverse edge bends the other way.
  const bend = Math.min(48, len * 0.25);
  const cx = (a.x + b.x) / 2 - uy * bend, cy = (a.y + b.y) / 2 + ux * bend;
  const s = towards(a, { x: cx, y: cy }, NODE_R);
  const e = towards(b, { x: cx, y: cy }, gap);
  const mid = { x: 0.25 * s.x + 0.5 * cx + 0.25 * e.x, y: 0.25 * s.y + 0.5 * cy + 0.25 * e.y };
  return { d: `M${s.x},${s.y} Q${cx},${cy} ${e.x},${e.y}`, mid };
}

function towards(from, to, distance) {
  const dx = to.x - from.x, dy = to.y - from.y;
  const len = Math.max(Math.hypot(dx, dy), 0.01);
  return { x: from.x + (dx / len) * distance, y: from.y + (dy / len) * distance };
}

function selfLoop(a) {
  const r = NODE_R;
  const s = { x: a.x - r * 0.6, y: a.y - r * 0.8 };
  const e = { x: a.x + r * 0.75, y: a.y - r * 0.95 };
  const d = `M${s.x},${s.y} C${a.x - 40},${a.y - 75} ${a.x + 40},${a.y - 75} ${e.x},${e.y}`;
  return { d, mid: { x: a.x, y: a.y - 62 } };
}

// Convex hull (monotone chain) of points; drawn with a thick round stroke for padding.
export function hullPath(points) {
  if (points.length === 0) return '';
  const pts = [...points].sort((p, q) => p.x - q.x || p.y - q.y);
  if (pts.length < 3) {
    const [p, q = p] = pts;
    return `M${p.x},${p.y} L${q.x},${q.y} Z`;
  }
  const cross = (o, a, b) => (a.x - o.x) * (b.y - o.y) - (a.y - o.y) * (b.x - o.x);
  const lower = [];
  for (const p of pts) {
    while (lower.length >= 2 && cross(lower[lower.length - 2], lower[lower.length - 1], p) <= 0) lower.pop();
    lower.push(p);
  }
  const upper = [];
  for (const p of [...pts].reverse()) {
    while (upper.length >= 2 && cross(upper[upper.length - 2], upper[upper.length - 1], p) <= 0) upper.pop();
    upper.push(p);
  }
  const hull = lower.slice(0, -1).concat(upper.slice(0, -1));
  return 'M' + hull.map((p) => `${p.x},${p.y}`).join(' L') + ' Z';
}
