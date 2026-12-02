# LEARN — Graph Explorer study guide

> This file is **generated** by `python -m ui.make_learn` from `docs/LEARN_template.md`.
> Every number in the tables below comes from actually running the code, so it always
> matches the CLI and the UI. Edit the template, not this file.

---

## 1. Hand trace: DFS on `directed_edge_types.txt`

Graph: `A→B, B→C, A→C, C→A, D→B`, start **A**, scope **forest**, adjacency list.
Colours: W = WHITE (undiscovered), G = GREY (on the recursion stack), B = BLACK (finished).

{{DFS_TRACE}}

**Result:** {{DFS_RESULT}}

---

## 2. Hand trace: BFS on `undirected_components.txt`

Graph: `1–2, 2–3, 4–5` plus isolated vertex `6`, start **1**, scope **forest**.

{{BFS_TRACE}}

**Result:** {{BFS_RESULT}}

---

## 3. Complexity: adjacency list vs adjacency matrix

The algorithm code is identical for both representations; only the cost of `neighbors(u)`
changes. A list pays `deg(u)` checks per call, a matrix pays `V` checks (a full row scan).

{{COMPLEXITY}}

---

## 4. Why it works (plain language)

### Why a back edge ⇔ a cycle
A back edge u→v goes to a vertex v that is GREY, which means v is still on the recursion
stack and is therefore an ancestor of u. The tree edges already give a path v → … → u, and
the back edge closes it back to v, so we have a cycle. Conversely, if there is a cycle, let v
be the first vertex of the cycle that DFS discovers. Every other vertex on the cycle is still
WHITE then, so all of them become descendants of v; the cycle edge that returns to v is then
examined while v is still GREY, which makes it a back edge. So "no back edge" is exactly "no cycle".

### Why decreasing finish time is a valid topological order
Take any edge u→v in a DAG and look at the moment DFS examines it. v cannot be GREY, because
that would be a back edge and the graph has no cycle. If v is WHITE it becomes a descendant of u
and finishes before u. If v is BLACK it has already finished. Either way f[v] < f[u]. So sorting
by decreasing finish time puts u before v for every edge, which is the definition of a
topological order. Prepending each vertex when it finishes produces exactly this sort for free.

### Why Kosaraju works
Squash every SCC into a single node: the result is a DAG (a cycle between SCCs would merge them).
The vertex with the largest finish time in pass 1 lies in a "source" SCC that no other SCC
points into. Reversing every edge turns that source into a "sink": in Gᵀ no edge leaves it
towards an unvisited SCC. So the pass-2 DFS started there visits exactly that SCC and stops.
The next root (next-largest finish time among unvisited vertices) is again in a source of what
remains, and the argument repeats, so each pass-2 tree is exactly one SCC.

### Why undirected DFS has no forward or cross edges
In an undirected graph every edge can be walked both ways. Suppose u–v with v already BLACK when
we look from u. Then v finished while u was undiscovered or still GREY; if u were undiscovered,
v would have walked the edge v–u and discovered u as its child. So u was GREY, meaning u is an
ancestor of v and the edge was already seen from v's side as a back edge. Edges to a WHITE vertex
are tree edges and edges to a GREY vertex are back edges, so only these two classes appear. The
code skips the parent edge and edges to BLACK vertices so each edge is classified exactly once.

---

## 5. Code reading order

1. **`algorithms/data_structures.py`** — `HashMap` (how hashing and chaining work), `Queue`
   (circular array), `MinHeap`, `merge_sort` and `comes_before` (natural label order).
2. **`algorithms/graph.py`** — `read_graph` (the file format and `ParseError`), then
   `AdjacencyList` vs `AdjacencyMatrix`. Only `neighbors()` really differs; note `edge_checks`.
3. **`algorithms/traversal.py`** — `bfs` (follow the queue), `shortest_path`, then the `DFS`
   class: colours, the clock, the four edge rules and the undirected special cases.
4. **`algorithms/topo_scc.py`** — `topological_sort` (reverse finish order), `find_cycle`,
   `kahn_topological_sort`, then `strongly_connected_components` (two DFS passes).
5. **`algorithms/complexity_check.py`** — how the Big-O claims are measured.
6. **`ui/tracer.py`** — how each `log(...)` call becomes one animation step.
7. **`ui/api.py`** then **`ui/server.py`** — calling the algorithms, then the HTTP wrapper.
8. **`ui/web/js/state.js` → `player.js` → `renderer.js` → `panels.js`** — the browser only
    picks snapshot k and draws it; it never runs an algorithm.

---

## 6. Likely viva questions

1. **What is the difference between the adjacency list and the matrix here?**
   The list stores only existing neighbours (O(V+E) space); the matrix stores a V×V grid (O(V²)).
   `neighbors(u)` costs deg(u) checks for the list and V checks for the matrix.
2. **Why do both representations give identical traversals?** Both return neighbours in the
   same natural sorted order and the algorithms only use the shared interface.
3. **Why is BFS's distance the shortest path?** The FIFO queue processes vertices in
   non-decreasing distance order, so the first discovery of v is along a shortest path.
4. **What do WHITE, GREY and BLACK mean?** Undiscovered; discovered but not finished (on the
   recursion stack in DFS); finished.
5. **What are d[u] and f[u]?** Discovery and finish timestamps from one global clock.
6. **State the parenthesis theorem.** For any u, v the intervals [d,f] are either disjoint or
   one is nested inside the other; nested means ancestor/descendant.
7. **How do you classify a directed edge u→v?** WHITE v: tree. GREY v: back. BLACK v with
   d[u] < d[v]: forward. BLACK v with d[u] > d[v]: cross.
8. **Why does a self-loop count as a back edge?** When u examines u, u is GREY.
9. **How do you get the cycle to report?** From back edge u→v, follow parent pointers from u
   up to v, reverse, and append v.
10. **Why does topological sort refuse graphs with a back edge?** A back edge means a cycle,
    and no linear order can put every vertex of a cycle before its successor.
11. **What is Kahn's algorithm used for here?** Only as a test oracle to cross-check the
    DFS-based order (both must satisfy "u before v" for every edge).
12. **What is an SCC?** A maximal set of vertices where every pair is mutually reachable.
13. **Why does Kosaraju reverse the graph?** Reversal turns the latest-finishing (source)
    SCC into a sink, so the pass-2 DFS cannot leave it.
14. **What does "component" mean for a directed graph?** It is ambiguous: weakly connected
    (ignore directions) or strongly connected (paths both ways). We report both.
15. **What is the difference between the 'forest' and 'reachable' scopes?** Reachable stops
    after the start's tree; forest continues from every unvisited vertex in sorted order.
16. **Why must tree edges = V − (number of trees)?** Each tree with k vertices has k−1 edges.
17. **Why is DFS recursive and is that a problem?** It mirrors the textbook; the recursion limit
    is raised modestly, which is fine for teaching-sized graphs but not for millions of vertices.
18. **Why are neighbours visited in sorted order?** Determinism: the CLI, UI, tests and these
    hand traces must agree exactly.
19. **How does the UI step backwards?** Every event carries a full state snapshot, so going to
    step k just redraws snapshot k; nothing is undone.
20. **What is the time complexity of Kosaraju?** O(V+E) with a list, O(V²) with a matrix:
    two DFS passes plus building Gᵀ.
21. **How does the app find the shortest path to a vertex?** BFS stores parent[v] when it first
    discovers v. Walking parent pointers from v back to the start and reversing gives the path;
    it is shortest because BFS discovers vertices in order of distance. If the walk ends at a
    different root, v is not reachable from the start.
22. **What does the speed chart prove?** On the same random graph the list makes E edge checks
    per traversal and the matrix V² — e.g. at V = 400, E = 800 that is 800 versus 160,000.
    Same answer, very different cost: O(V + E) versus O(V²).
23. **How does the generator guarantee a DAG?** Every vertex gets a hidden random rank and every
    edge points from lower to higher rank, so following edges always increases the rank and can
    never return to where it started.
