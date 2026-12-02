"""Random graph generator for practice graphs and the list-vs-matrix benchmark.

The generator returns ordinary GraphData (the same thing the parser produces), so
random graphs flow through exactly the same code as hand-written files.
"""

from __future__ import annotations

import math
import random
import string

from algorithms.data_structures import HashMap, HashSet
from algorithms.graph import GraphData

MAX_VERTICES = 20000


def labels_for(n: int) -> list[str]:
    """A..Z when there are at most 26 vertices (easier to read aloud), else 1..n."""
    if n <= 26:
        return list(string.ascii_uppercase[:n])
    return [str(i) for i in range(1, n + 1)]


def max_edges(n: int, directed: bool, dag: bool) -> int:
    """Largest number of distinct edges without self-loops."""
    pairs = n * (n - 1) // 2
    return pairs if (dag or not directed) else 2 * pairs


def circle_positions(nodes: list[str]) -> dict[str, tuple[float, float]]:
    """Place vertices evenly on a circle whose size grows with the vertex count."""
    radius = max(160.0, 34.0 * len(nodes) / math.pi)
    centre = radius + 60
    positions = {}
    for i, label in enumerate(nodes):
        angle = 2 * math.pi * i / max(1, len(nodes)) - math.pi / 2
        positions[label] = (round(centre + radius * math.cos(angle)),
                            round(centre + radius * math.sin(angle)))
    return positions


def random_graph(
    n: int,
    m: int,
    directed: bool = True,
    connected: bool = False,
    dag: bool = False,
    seed: int | None = None,
) -> GraphData:
    """Build a random simple graph with n vertices and (at most) m edges.

    Idea: if `connected`, first join every vertex to a random earlier one (a random
    spanning tree rooted at the first vertex, n-1 edges, pointing away from the
    root so every vertex is reachable from it), then add random extra edges until
    there are m. If
    `dag`, vertices get a hidden random rank and every edge points from lower rank
    to higher rank, so a cycle is impossible. A set of used pairs prevents
    duplicates; self-loops are never generated.

    Complexity: O(n + m) expected while m is well below the maximum; near the
    maximum it falls back to listing all free pairs, O(n^2).

    Invariant: `used` always holds exactly the edges already added (for undirected
    graphs as sorted pairs), so no edge is added twice.
    """
    if n < 1 or n > MAX_VERTICES:
        raise ValueError(f"number of vertices must be between 1 and {MAX_VERTICES}")
    if m < 0:
        raise ValueError("number of edges cannot be negative")
    dag = dag and directed
    rng = random.Random(seed)
    nodes = labels_for(n)
    rank = list(range(n))
    rng.shuffle(rank)
    m = min(m, max_edges(n, directed, dag))
    edges: list[tuple[str, str]] = []
    used = HashSet()  # our own hash set of edges already added

    def key(a: int, b: int) -> tuple[int, int]:
        return (min(a, b), max(a, b)) if not directed else (a, b)

    def orient(a: int, b: int) -> tuple[int, int]:
        if dag:
            return (a, b) if rank[a] < rank[b] else (b, a)
        return (a, b) if rng.random() < 0.5 else (b, a)

    def add(a: int, b: int, fixed: bool = False) -> bool:
        if not fixed:
            a, b = orient(a, b)
        if a == b or key(a, b) in used:
            return False
        used.add(key(a, b))
        edges.append((nodes[a], nodes[b]))
        return True

    if connected:
        # Random spanning tree rooted at the first vertex, edges pointing away from
        # it, so in a directed graph every vertex is reachable from vertex 0 (A).
        order = [0] + rng.sample(range(1, n), n - 1)
        if dag:
            for position, vertex in enumerate(order):
                rank[vertex] = position
        for i in range(1, n):
            if len(edges) >= m:
                break
            add(order[rng.randrange(i)], order[i], fixed=True)

    attempts = 0
    while len(edges) < m and attempts < 20 * m + 100:
        attempts += 1
        add(rng.randrange(n), rng.randrange(n))
    if len(edges) < m:  # very dense request: pick from the pairs that are still free
        free = [(a, b) for a in range(n) for b in range(n) if a != b]
        rng.shuffle(free)
        for a, b in free:
            if len(edges) >= m:
                break
            add(a, b)

    data = GraphData(directed)
    data.nodes = nodes
    data.edges = edges
    positions = circle_positions(nodes)
    data.positions = HashMap()
    for label in nodes:
        data.positions[label] = positions[label]
    return data


def to_text(data: GraphData, comment: str = "") -> str:
    """Write GraphData in the edge-list file format (so it can be saved and reloaded)."""
    lines = [f"# {comment}"] if comment else []
    lines.append("directed" if data.directed else "undirected")
    for label in data.nodes:
        x, y = data.positions.get(label, (0, 0))
        lines.append(f"node {label} {x} {y}")
    lines.extend(f"{u} {v}" for u, v in data.edges)
    return "\n".join(lines) + "\n"
