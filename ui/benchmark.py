"""Measure adjacency list vs adjacency matrix on random graphs of growing size.

The same algorithm runs on the same random graph twice (once per representation);
only the cost of neighbors(u) differs, so the edge-check counts show the
O(V + E) versus O(V^2) difference directly. Wall-clock time is reported too, but
edge checks are the fair measure (they do not depend on the computer).
"""

from __future__ import annotations

import time

from algorithms.graph import make_graph
from algorithms.topo_scc import strongly_connected_components, topological_sort
from algorithms.traversal import bfs, dfs

from .generate import random_graph

DEFAULT_SIZES = [10, 25, 50, 100, 200, 400]
MAX_BENCH_VERTICES = 1000
RUNNERS = {
    "bfs": lambda g: bfs(g),
    "dfs": lambda g: dfs(g),
    "topo": lambda g: topological_sort(g),
    "scc": lambda g: strongly_connected_components(g),
}


def measure(data, algo: str, representation: str) -> tuple[int, float]:
    """Run `algo` once without recording events; return (edge checks, milliseconds)."""
    graph = make_graph(data, representation)
    began = time.perf_counter()
    result = RUNNERS[algo](graph)
    elapsed = (time.perf_counter() - began) * 1000
    checks = graph.edge_checks
    if algo == "scc":  # Kosaraju's second pass runs on the reversed graph G^T
        checks += result[2].graph.edge_checks
    return checks, round(elapsed, 3)


def run_benchmark(
    algo: str = "dfs",
    sizes: list[int] | None = None,
    edges_per_vertex: float = 2.0,
    directed: bool = True,
    seed: int = 7,
) -> dict:
    """For each size V: build one random graph with about edges_per_vertex * V edges,
    run `algo` on the list and on the matrix, and record checks and time.

    Topological sort uses random DAGs (it refuses graphs with cycles); topological
    sort and SCC need directed graphs, so `directed` is forced on for them.

    Complexity of the benchmark itself: dominated by the matrix runs, O(sum V^2).
    """
    if algo not in RUNNERS:
        raise ValueError(f"unknown algorithm '{algo}'")
    sizes = sorted({int(s) for s in (sizes or DEFAULT_SIZES)})
    if not sizes or sizes[0] < 2 or sizes[-1] > MAX_BENCH_VERTICES:
        raise ValueError(f"sizes must be between 2 and {MAX_BENCH_VERTICES}")
    if not 0 <= edges_per_vertex <= 20:
        raise ValueError("edges per vertex must be between 0 and 20")
    directed = directed or algo in ("topo", "scc")

    rows = []
    for n in sizes:
        data = random_graph(n, round(edges_per_vertex * n), directed=directed,
                            dag=(algo == "topo"), seed=seed + n)
        list_checks, list_ms = measure(data, algo, "list")
        matrix_checks, matrix_ms = measure(data, algo, "matrix")
        rows.append({
            "V": n,
            "E": len(data.edges),
            "list_checks": list_checks,
            "matrix_checks": matrix_checks,
            "list_ms": list_ms,
            "matrix_ms": matrix_ms,
            "ratio": round(matrix_checks / list_checks, 1) if list_checks else None,
        })
    return {"algo": algo, "directed": directed, "edges_per_vertex": edges_per_vertex,
            "rows": rows}
