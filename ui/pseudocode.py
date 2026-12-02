"""Pseudocode shown in the UI. Every line has a stable id.

Each event carries `pseudo_line` = one of these ids, so the UI can highlight the
line that is "executing" at that step. Indentation is part of the text.
"""

from __future__ import annotations

BFS_LINES = [
    ("bfs-loop", "for each s in [start] + other vertices (sorted):"),
    ("bfs-if", "    if color[s] == WHITE: BFS-VISIT(s)      // new tree"),
    ("bfs-visit", "BFS-VISIT(s):"),
    ("bfs-init", "    color[s] = GREY; dist[s] = 0; ENQUEUE(Q, s)"),
    ("bfs-while", "    while Q is not empty:"),
    ("bfs-dequeue", "        u = DEQUEUE(Q)"),
    ("bfs-for", "        for each v in Adj[u]  (sorted):"),
    ("bfs-white", "            if color[v] == WHITE:"),
    ("bfs-discover", "                color[v] = GREY; parent[v] = u   // tree edge"),
    ("bfs-dist", "                dist[v] = dist[u] + 1"),
    ("bfs-enqueue", "                ENQUEUE(Q, v)"),
    ("bfs-finish", "        color[u] = BLACK"),
]

DFS_DIRECTED_LINES = [
    ("dfs-start", "DFS(G):  time = 0"),
    ("dfs-loop", "    for each u in [start] + other vertices (sorted):"),
    ("dfs-if", "        if color[u] == WHITE: DFS-VISIT(u)   // new tree"),
    ("dfs-visit", "DFS-VISIT(u):"),
    ("dfs-discover", "    time += 1; d[u] = time; color[u] = GREY"),
    ("dfs-for", "    for each v in Adj[u]  (sorted):"),
    ("dfs-tree", "        if color[v] == WHITE: TREE; parent[v] = u; DFS-VISIT(v)"),
    ("dfs-back", "        elif color[v] == GREY: BACK edge  (cycle!)"),
    ("dfs-forward", "        elif d[u] < d[v]:      FORWARD edge"),
    ("dfs-cross", "        else:                  CROSS edge"),
    ("dfs-finish", "    color[u] = BLACK; time += 1; f[u] = time"),
]

DFS_UNDIRECTED_LINES = [
    ("dfs-start", "DFS(G):  time = 0"),
    ("dfs-loop", "    for each u in [start] + other vertices (sorted):"),
    ("dfs-if", "        if color[u] == WHITE: DFS-VISIT(u)   // new tree"),
    ("dfs-visit", "DFS-VISIT(u):"),
    ("dfs-discover", "    time += 1; d[u] = time; color[u] = GREY"),
    ("dfs-for", "    for each v in Adj[u]  (sorted):"),
    ("dfs-parent", "        if v == parent[u]: skip   // the edge we arrived on"),
    ("dfs-tree", "        elif color[v] == WHITE: TREE; parent[v] = u; DFS-VISIT(v)"),
    ("dfs-back", "        elif color[v] == GREY: BACK edge  (cycle!)"),
    ("dfs-black", "        else: skip   // BLACK: already classified from v's side"),
    ("dfs-finish", "    color[u] = BLACK; time += 1; f[u] = time"),
]

TOPO_LINES = [
    ("topo-start", "TOPOLOGICAL-SORT(G):"),
    ("topo-dfs", "    run DFS(G) over the whole forest"),
    ("topo-prepend", "    when u finishes: insert u at the FRONT of the order"),
    ("topo-check", "    if any BACK edge exists: not a DAG -> report a cycle"),
    ("topo-return", "    return order   // decreasing finish time"),
]

SCC_LINES = [
    ("scc-start", "KOSARAJU(G):"),
    ("scc-pass1", "    1. DFS(G) over the forest to get finish times f[u]"),
    ("scc-transpose", "    2. build G^T by reversing every edge"),
    ("scc-pass2", "    3. DFS(G^T), choosing roots in decreasing f[u]"),
    ("scc-tree", "    4. each DFS tree of step 3 is one SCC"),
]


def _as_dicts(lines: list[tuple[str, str]]) -> list[dict]:
    return [{"id": line_id, "text": text} for line_id, text in lines]


def get_pseudocode(algo: str, directed: bool) -> list[dict]:
    """Return the pseudocode lines for an algorithm (with stable ids)."""
    dfs_lines = DFS_DIRECTED_LINES if directed else DFS_UNDIRECTED_LINES
    if algo == "bfs":
        return _as_dicts(BFS_LINES)
    if algo == "dfs":
        return _as_dicts(dfs_lines)
    if algo == "topo":
        return _as_dicts(TOPO_LINES + DFS_DIRECTED_LINES)
    if algo == "scc":
        return _as_dicts(SCC_LINES + DFS_DIRECTED_LINES)
    raise ValueError(f"unknown algorithm '{algo}'")


def line_ids(algo: str, directed: bool) -> set[str]:
    return {line["id"] for line in get_pseudocode(algo, directed)}
