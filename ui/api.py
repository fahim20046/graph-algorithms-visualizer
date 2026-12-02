"""Functions behind the HTTP API (and the CLI).

They call the algorithms in `algorithms/`, attach a Tracer so the browser can replay
every step, and turn the results into plain JSON-friendly dicts. No graph algorithm
is implemented here.
"""

from __future__ import annotations

import os

from algorithms.graph import ParseError, make_graph, read_graph
from algorithms.topo_scc import strongly_connected_components, topological_sort
from algorithms.traversal import bfs, connected_components, dfs, shortest_path

from .benchmark import run_benchmark
from .generate import random_graph, to_text
from .pseudocode import get_pseudocode
from .tracer import Tracer

ALGORITHMS = {"bfs": "Breadth-first search", "dfs": "Depth-first search",
              "topo": "Topological sort", "scc": "Strongly connected components"}
DATA_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "data")
EDGE_TYPES = ("tree", "back", "forward", "cross")
DIRECTED_NOTE = (
    "For a directed graph 'component' is ambiguous: WEAKLY connected components "
    "ignore edge directions, STRONGLY connected components need a path both ways."
)


# ---------------------------------------------------------------- conversions for JSON

def as_dict(table, keys) -> dict:
    """Our HashMap -> a plain dict (only for sending to the browser / printing)."""
    return {k: table[k] for k in keys}


def error_dict(err: ParseError) -> dict:
    return {"line": err.line_no, "text": err.text, "message": err.message, "hint": err.hint}


def graph_data_dict(data) -> dict:
    nodes = []
    for label in data.nodes:
        node: dict = {"id": label}
        if label in data.positions:
            node["x"], node["y"] = data.positions[label]
        nodes.append(node)
    return {"directed": data.directed, "nodes": nodes,
            "edges": [{"u": u, "v": v} for u, v in data.edges], "warnings": list(data.warnings)}


def grouped_edges(search) -> dict:
    return {kind: [[u, v] for u, v in search.edges_of_type(kind)] for kind in EDGE_TYPES}


def adjacency_for_display(graph) -> tuple[dict, list[list[int]]]:
    """Adjacency list and matrix for the Structure tab (reads the storage directly,
    so it does not add to the edge-check counter)."""
    vertices = graph.vertices()
    if hasattr(graph, "adj"):
        lists = {u: list(graph.adj[u]) for u in vertices}
        matrix = [[1 if v in lists[u] else 0 for v in vertices] for u in vertices]
    else:
        matrix = [list(row) for row in graph.matrix]
        lists = {u: [vertices[j] for j, bit in enumerate(matrix[i]) if bit] for i, u in enumerate(vertices)}
    return lists, matrix


def _structure(graph) -> dict:
    lists, matrix = adjacency_for_display(graph)
    reversed_lists, reversed_matrix = adjacency_for_display(graph.reversed())
    return {"vertices": graph.vertices(), "list": lists, "matrix": matrix,
            "reversed_list": reversed_lists, "reversed_matrix": reversed_matrix}


MAX_PUBLIC_CHARS = 100_000
MAX_PUBLIC_VERTICES = 300
MAX_PUBLIC_EDGES = 3000


def public_size_problem(text: str) -> str | None:
    """In hosting mode, refuse graphs too big to animate (the trace stores a snapshot per step)."""
    if len(text) > MAX_PUBLIC_CHARS:
        return f"This online demo accepts files up to {MAX_PUBLIC_CHARS:,} characters."
    try:
        data = read_graph(text)
    except ParseError:
        return None  # let the normal code report the parse error with its line number
    if len(data.nodes) > MAX_PUBLIC_VERTICES or len(data.edges) > MAX_PUBLIC_EDGES:
        return (f"This online demo handles up to {MAX_PUBLIC_VERTICES} vertices and "
                f"{MAX_PUBLIC_EDGES} edges. Run the project locally for bigger graphs.")
    return None


def _error(message: str) -> dict:
    return {"ok": False, "error": message}


# ---------------------------------------------------------------- endpoints

def list_samples() -> list[dict]:
    """Every .txt file in data/, with its text."""
    samples = []
    for name in sorted(os.listdir(DATA_DIR)):
        if name.endswith(".txt"):
            with open(os.path.join(DATA_DIR, name), encoding="utf-8") as handle:
                samples.append({"name": name, "text": handle.read()})
    return samples


def parse_graph(text: str) -> dict:
    """Parse text into nodes/edges for the UI, or return a structured error."""
    try:
        data = read_graph(text)
    except ParseError as err:
        return {"ok": False, "error": str(err), "parse_error": error_dict(err)}
    result = graph_data_dict(data)
    result["ok"] = True
    return result


def make_random_graph(n: int, m: int, directed: bool = True, connected: bool = False,
                      dag: bool = False, seed: int | None = None) -> dict:
    """Generate a random graph and return it as edge-list text (plus a suggested name)."""
    if not isinstance(n, (int, float)) or n > 200:
        return _error("the app draws at most 200 random vertices")
    try:
        data = random_graph(int(n), int(m), bool(directed), bool(connected), bool(dag), seed)
    except (TypeError, ValueError) as err:
        return _error(str(err))
    kind = "DAG" if dag and directed else "directed" if directed else "undirected"
    comment = f"random {kind} graph: {len(data.nodes)} vertices, {len(data.edges)} edges"
    if seed is not None:
        comment += f", seed {seed}"
    return {"ok": True, "text": to_text(data, comment), "name": f"random-{len(data.nodes)}v",
            "V": len(data.nodes), "E": len(data.edges)}


def benchmark(algo: str = "dfs", sizes: list[int] | None = None,
              edges_per_vertex: float = 2.0, directed: bool = True) -> dict:
    """List vs matrix edge checks on random graphs of growing size."""
    try:
        result = run_benchmark(algo, sizes, float(edges_per_vertex), bool(directed))
    except (TypeError, ValueError) as err:
        return _error(str(err))
    result["ok"] = True
    result["algo_name"] = ALGORITHMS[algo]
    return result


def components_summary(data, kind: str, start: str | None) -> dict:
    """Connected (undirected) or weakly + strongly connected (directed) components."""
    graph = make_graph(data, kind)  # a fresh graph, so the edge-check count is not affected
    if not data.directed:
        comps = connected_components(graph, start)
        return {"kind": "undirected", "count": len(comps), "components": comps,
                "note": "Undirected: each DFS tree of the forest is one connected component."}
    weak = connected_components(graph, start)
    sccs, _, _ = strongly_connected_components(graph, start)
    return {"kind": "directed", "weak_count": len(weak), "weak_components": weak,
            "scc_count": len(sccs), "sccs": sccs, "note": DIRECTED_NOTE}


def summarise(algo: str, graph, start, scope: str, log) -> dict:
    """Run one algorithm from algorithms/ and describe its result as plain data."""
    vertices = graph.vertices()
    if algo == "bfs":
        order, dist, parent, tree_edges, trees = bfs(graph, start, scope, log)
        root = order[0] if order else None
        edges = [[u, v] for u, v in tree_edges]
        return {"paths": {v: shortest_path(parent, v, root) for v in vertices},
                "order": order, "dist": as_dict(dist, vertices), "parent": as_dict(parent, vertices),
                "tree_edges": edges, "trees": trees, "edge_classes": {"tree": edges}}
    if algo == "dfs":
        search = dfs(graph, start, scope, log)
        return {"order": search.order, "d": as_dict(search.d, vertices), "f": as_dict(search.f, vertices),
                "parent": as_dict(search.parent, vertices), "tree_edges": grouped_edges(search)["tree"],
                "edge_classes": grouped_edges(search), "trees": len(search.trees),
                "tree_members": search.trees}
    if algo == "topo":
        order, cycle, search = topological_sort(graph, start, log)
        return {"d": as_dict(search.d, vertices), "f": as_dict(search.f, vertices),
                "parent": as_dict(search.parent, vertices), "order_visited": search.order,
                "edge_classes": grouped_edges(search), "trees": len(search.trees),
                "is_dag": order is not None, "topo": order, "cycle": cycle}
    sccs, first, second = strongly_connected_components(graph, start, log)
    return {"sccs": sccs, "scc_count": len(sccs), "pass1_f": as_dict(first.f, vertices),
            "pass1_d": as_dict(first.d, vertices), "pass1_edge_classes": grouped_edges(first),
            "pass2_roots": [tree[0] for tree in second.trees],
            "finish_order": [first.finish_order[i] for i in range(len(first.finish_order) - 1, -1, -1)]}


def run_algorithm(
    text: str,
    algo: str,
    start: str | None = None,
    repr: str = "list",
    scope: str = "forest",
) -> dict:
    """Parse `text`, run `algo` on the chosen representation, return everything the UI needs."""
    if algo not in ALGORITHMS:
        return _error(f"Unknown algorithm '{algo}'. Choose one of: {', '.join(ALGORITHMS)}.")
    if repr not in ("list", "matrix"):
        return _error(f"Unknown representation '{repr}'. Use 'list' or 'matrix'.")
    if scope not in ("reachable", "forest"):
        return _error(f"Unknown scope '{scope}'. Use 'reachable' or 'forest'.")
    try:
        data = read_graph(text)
    except ParseError as err:
        return {"ok": False, "error": str(err), "parse_error": error_dict(err)}

    graph = make_graph(data, repr)
    vertices = graph.vertices()
    if start in ("", None):
        start = vertices[0] if vertices else None
    elif start not in vertices:
        listed = ", ".join(vertices) if vertices else "(none)"
        return _error(f"Start node '{start}' does not exist. Vertices: {listed}.")

    # Topological sort and SCC are defined on the whole graph, so always use forest.
    used_scope = "forest" if algo in ("topo", "scc") else scope
    tracer = Tracer(algo, graph)
    try:
        summary = summarise(algo, graph, start, used_scope, tracer)
    except ValueError as err:  # e.g. topological sort on an undirected graph
        return _error(str(err))

    summary["components"] = components_summary(data, repr, start)
    if used_scope == "reachable":
        summary["note"] = ("Scope 'reachable': only vertices reachable from the start were "
                           "visited. Component counts always use the full forest.")
    events = tracer.events
    return {
        "ok": True,
        "algo": algo,
        "algo_name": ALGORITHMS[algo],
        "repr": repr,
        "scope": used_scope,
        "directed": data.directed,
        "start": start,
        "vertices": vertices,
        "summary": summary,
        "events": events,
        "pseudocode": get_pseudocode(algo, data.directed),
        "structure": _structure(graph),
        "stats": {
            "V": len(vertices),
            "E": len(data.edges),
            "edge_checks": events[-1]["snapshot"]["checks"] if events else 0,
            "events": len(events),
        },
        "warnings": data.warnings,
    }
