# LEARN — Graph Explorer study guide

> This file is **generated** by `python -m ui.make_learn` from `docs/LEARN_template.md`.
> Every number in the tables below comes from actually running the code, so it always
> matches the CLI and the UI. Edit the template, not this file.

---

## 1. Hand trace: DFS on `directed_edge_types.txt`

Graph: `A→B, B→C, A→C, C→A, D→B`, start **A**, scope **forest**, adjacency list.
Colours: W = WHITE (undiscovered), G = GREY (on the recursion stack), B = BLACK (finished).

| # | event | explanation | colours | call stack | d/f so far |
|---|---|---|---|---|---|
| 1 | phase | Start DFS: every vertex is WHITE and the clock is 0. | A:W B:W C:W D:W | – | – |
| 2 | start_tree | A is still WHITE, so DFS tree #1 starts at A. | A:W B:W C:W D:W | – | – |
| 3 | push_call | Call DFS-VISIT(A): push A onto the call stack. | A:W B:W C:W D:W | A | – |
| 4 | discover | Discover A: d[A] = 1 and colour it GREY (it is on the recursion stack now). | A:G B:W C:W D:W | A | A:1/– |
| 5 | examine_edge | Examining A→B: check the colour of B. | A:G B:W C:W D:W | A | A:1/– |
| 6 | classify_edge | Examining A→B: B is WHITE (undiscovered) → TREE edge; parent[B] = A, recurse into B. | A:G B:W C:W D:W | A | A:1/– |
| 7 | push_call | Call DFS-VISIT(B): push B onto the call stack. | A:G B:W C:W D:W | A B | A:1/– |
| 8 | discover | Discover B: d[B] = 2 and colour it GREY (it is on the recursion stack now). | A:G B:G C:W D:W | A B | A:1/– B:2/– |
| 9 | examine_edge | Examining B→C: check the colour of C. | A:G B:G C:W D:W | A B | A:1/– B:2/– |
| 10 | classify_edge | Examining B→C: C is WHITE (undiscovered) → TREE edge; parent[C] = B, recurse into C. | A:G B:G C:W D:W | A B | A:1/– B:2/– |
| 11 | push_call | Call DFS-VISIT(C): push C onto the call stack. | A:G B:G C:W D:W | A B C | A:1/– B:2/– |
| 12 | discover | Discover C: d[C] = 3 and colour it GREY (it is on the recursion stack now). | A:G B:G C:G D:W | A B C | A:1/– B:2/– C:3/– |
| 13 | examine_edge | Examining C→A: check the colour of A. | A:G B:G C:G D:W | A B C | A:1/– B:2/– C:3/– |
| 14 | classify_edge | Examining C→A: A is GREY (still on the recursion stack) → BACK edge, so the graph has a cycle. | A:G B:G C:G D:W | A B C | A:1/– B:2/– C:3/– |
| 15 | finish | All neighbours of C are done: colour C BLACK and set f[C] = 4. | A:G B:G C:B D:W | A B C | A:1/– B:2/– C:3/4 |
| 16 | pop_call | Return from DFS-VISIT(C): pop C; back in DFS-VISIT(B). | A:G B:G C:B D:W | A B | A:1/– B:2/– C:3/4 |
| 17 | finish | All neighbours of B are done: colour B BLACK and set f[B] = 5. | A:G B:B C:B D:W | A B | A:1/– B:2/5 C:3/4 |
| 18 | pop_call | Return from DFS-VISIT(B): pop B; back in DFS-VISIT(A). | A:G B:B C:B D:W | A | A:1/– B:2/5 C:3/4 |
| 19 | examine_edge | Examining A→C: check the colour of C. | A:G B:B C:B D:W | A | A:1/– B:2/5 C:3/4 |
| 20 | classify_edge | Examining A→C: C is BLACK and d[A] = 1 < d[C] = 3 → FORWARD edge (C is a descendant already finished). | A:G B:B C:B D:W | A | A:1/– B:2/5 C:3/4 |
| 21 | finish | All neighbours of A are done: colour A BLACK and set f[A] = 6. | A:B B:B C:B D:W | A | A:1/6 B:2/5 C:3/4 |
| 22 | pop_call | Return from DFS-VISIT(A): pop A; back in the main loop. | A:B B:B C:B D:W | – | A:1/6 B:2/5 C:3/4 |
| 23 | start_tree | D is still WHITE, so DFS tree #2 starts at D. | A:B B:B C:B D:W | – | A:1/6 B:2/5 C:3/4 |
| 24 | push_call | Call DFS-VISIT(D): push D onto the call stack. | A:B B:B C:B D:W | D | A:1/6 B:2/5 C:3/4 |
| 25 | discover | Discover D: d[D] = 7 and colour it GREY (it is on the recursion stack now). | A:B B:B C:B D:G | D | A:1/6 B:2/5 C:3/4 D:7/– |
| 26 | examine_edge | Examining D→B: check the colour of B. | A:B B:B C:B D:G | D | A:1/6 B:2/5 C:3/4 D:7/– |
| 27 | classify_edge | Examining D→B: B is BLACK and d[D] = 7 > d[B] = 2 → CROSS edge (B is in a finished, unrelated part of the forest). | A:B B:B C:B D:G | D | A:1/6 B:2/5 C:3/4 D:7/– |
| 28 | finish | All neighbours of D are done: colour D BLACK and set f[D] = 8. | A:B B:B C:B D:B | D | A:1/6 B:2/5 C:3/4 D:7/8 |
| 29 | pop_call | Return from DFS-VISIT(D): pop D; back in the main loop. | A:B B:B C:B D:B | – | A:1/6 B:2/5 C:3/4 D:7/8 |

**Result:** d/f = A 1/6, B 2/5, C 3/4, D 7/8. Edge classes — tree: A→B, B→C; back: C→A; forward: A→C; cross: D→B.

---

## 2. Hand trace: BFS on `undirected_components.txt`

Graph: `1–2, 2–3, 4–5` plus isolated vertex `6`, start **1**, scope **forest**.

| # | event | explanation | colours | queue (front→back) | dist so far |
|---|---|---|---|---|---|
| 1 | start_tree | 1 is still WHITE, so BFS tree #1 starts at 1. | 1:W 2:W 3:W 4:W 5:W 6:W | – | – |
| 2 | discover | Discover 1: colour it GREY and set dist[1] = 0 (it is the root). | 1:G 2:W 3:W 4:W 5:W 6:W | – | 1:0 |
| 3 | enqueue | Enqueue 1. Queue = [1]. | 1:G 2:W 3:W 4:W 5:W 6:W | 1 | 1:0 |
| 4 | dequeue | Dequeue 1 from the front of the queue and scan its neighbours. | 1:G 2:W 3:W 4:W 5:W 6:W | – | 1:0 |
| 5 | examine_edge | Examining 1–2: 2 is WHITE, so we have found it for the first time. | 1:G 2:W 3:W 4:W 5:W 6:W | – | 1:0 |
| 6 | discover | Discover 2 through tree edge 1–2: colour GREY, parent[2] = 1. | 1:G 2:G 3:W 4:W 5:W 6:W | – | 1:0 |
| 7 | set_distance | dist[2] = dist[1] + 1 = 1 — the shortest number of edges from the root. | 1:G 2:G 3:W 4:W 5:W 6:W | – | 1:0 2:1 |
| 8 | enqueue | Enqueue 2 at the back. Queue = [2]. | 1:G 2:G 3:W 4:W 5:W 6:W | 2 | 1:0 2:1 |
| 9 | finish | Every neighbour of 1 has been examined: colour 1 BLACK. | 1:B 2:G 3:W 4:W 5:W 6:W | 2 | 1:0 2:1 |
| 10 | dequeue | Dequeue 2 from the front of the queue and scan its neighbours. | 1:B 2:G 3:W 4:W 5:W 6:W | – | 1:0 2:1 |
| 11 | examine_edge | Examining 2–1: 1 is BLACK (already discovered), so nothing to do. | 1:B 2:G 3:W 4:W 5:W 6:W | – | 1:0 2:1 |
| 12 | examine_edge | Examining 2–3: 3 is WHITE, so we have found it for the first time. | 1:B 2:G 3:W 4:W 5:W 6:W | – | 1:0 2:1 |
| 13 | discover | Discover 3 through tree edge 2–3: colour GREY, parent[3] = 2. | 1:B 2:G 3:G 4:W 5:W 6:W | – | 1:0 2:1 |
| 14 | set_distance | dist[3] = dist[2] + 1 = 2 — the shortest number of edges from the root. | 1:B 2:G 3:G 4:W 5:W 6:W | – | 1:0 2:1 3:2 |
| 15 | enqueue | Enqueue 3 at the back. Queue = [3]. | 1:B 2:G 3:G 4:W 5:W 6:W | 3 | 1:0 2:1 3:2 |
| 16 | finish | Every neighbour of 2 has been examined: colour 2 BLACK. | 1:B 2:B 3:G 4:W 5:W 6:W | 3 | 1:0 2:1 3:2 |
| 17 | dequeue | Dequeue 3 from the front of the queue and scan its neighbours. | 1:B 2:B 3:G 4:W 5:W 6:W | – | 1:0 2:1 3:2 |
| 18 | examine_edge | Examining 3–2: 2 is BLACK (already discovered), so nothing to do. | 1:B 2:B 3:G 4:W 5:W 6:W | – | 1:0 2:1 3:2 |
| 19 | finish | Every neighbour of 3 has been examined: colour 3 BLACK. | 1:B 2:B 3:B 4:W 5:W 6:W | – | 1:0 2:1 3:2 |
| 20 | start_tree | 4 is still WHITE, so BFS tree #2 starts at 4. | 1:B 2:B 3:B 4:W 5:W 6:W | – | 1:0 2:1 3:2 |
| 21 | discover | Discover 4: colour it GREY and set dist[4] = 0 (it is the root). | 1:B 2:B 3:B 4:G 5:W 6:W | – | 1:0 2:1 3:2 4:0 |
| 22 | enqueue | Enqueue 4. Queue = [4]. | 1:B 2:B 3:B 4:G 5:W 6:W | 4 | 1:0 2:1 3:2 4:0 |
| 23 | dequeue | Dequeue 4 from the front of the queue and scan its neighbours. | 1:B 2:B 3:B 4:G 5:W 6:W | – | 1:0 2:1 3:2 4:0 |
| 24 | examine_edge | Examining 4–5: 5 is WHITE, so we have found it for the first time. | 1:B 2:B 3:B 4:G 5:W 6:W | – | 1:0 2:1 3:2 4:0 |
| 25 | discover | Discover 5 through tree edge 4–5: colour GREY, parent[5] = 4. | 1:B 2:B 3:B 4:G 5:G 6:W | – | 1:0 2:1 3:2 4:0 |
| 26 | set_distance | dist[5] = dist[4] + 1 = 1 — the shortest number of edges from the root. | 1:B 2:B 3:B 4:G 5:G 6:W | – | 1:0 2:1 3:2 4:0 5:1 |
| 27 | enqueue | Enqueue 5 at the back. Queue = [5]. | 1:B 2:B 3:B 4:G 5:G 6:W | 5 | 1:0 2:1 3:2 4:0 5:1 |
| 28 | finish | Every neighbour of 4 has been examined: colour 4 BLACK. | 1:B 2:B 3:B 4:B 5:G 6:W | 5 | 1:0 2:1 3:2 4:0 5:1 |
| 29 | dequeue | Dequeue 5 from the front of the queue and scan its neighbours. | 1:B 2:B 3:B 4:B 5:G 6:W | – | 1:0 2:1 3:2 4:0 5:1 |
| 30 | examine_edge | Examining 5–4: 4 is BLACK (already discovered), so nothing to do. | 1:B 2:B 3:B 4:B 5:G 6:W | – | 1:0 2:1 3:2 4:0 5:1 |
| 31 | finish | Every neighbour of 5 has been examined: colour 5 BLACK. | 1:B 2:B 3:B 4:B 5:B 6:W | – | 1:0 2:1 3:2 4:0 5:1 |
| 32 | start_tree | 6 is still WHITE, so BFS tree #3 starts at 6. | 1:B 2:B 3:B 4:B 5:B 6:W | – | 1:0 2:1 3:2 4:0 5:1 |
| 33 | discover | Discover 6: colour it GREY and set dist[6] = 0 (it is the root). | 1:B 2:B 3:B 4:B 5:B 6:G | – | 1:0 2:1 3:2 4:0 5:1 6:0 |
| 34 | enqueue | Enqueue 6. Queue = [6]. | 1:B 2:B 3:B 4:B 5:B 6:G | 6 | 1:0 2:1 3:2 4:0 5:1 6:0 |
| 35 | dequeue | Dequeue 6 from the front of the queue and scan its neighbours. | 1:B 2:B 3:B 4:B 5:B 6:G | – | 1:0 2:1 3:2 4:0 5:1 6:0 |
| 36 | finish | Every neighbour of 6 has been examined: colour 6 BLACK. | 1:B 2:B 3:B 4:B 5:B 6:B | – | 1:0 2:1 3:2 4:0 5:1 6:0 |

**Result:** visit order 1, 2, 3, 4, 5, 6; tree edges 1–2, 2–3, 4–5; 3 components: {1, 2, 3}, {4, 5}, {6}.

---

## 3. Complexity: adjacency list vs adjacency matrix

The algorithm code is identical for both representations; only the cost of `neighbors(u)`
changes. A list pays `deg(u)` checks per call, a matrix pays `V` checks (a full row scan).

| algorithm | time (list) | time (matrix) | space (list / matrix) | measured checks: list | measured checks: matrix |
|---|---|---|---|---|---|
| Breadth-first search | O(V + E) | O(V²) | O(V + E) / O(V²) | 19 | 196 |
| Depth-first search | O(V + E) | O(V²) | O(V + E) / O(V²) | 19 | 196 |
| Topological sort | O(V + E) | O(V²) | O(V + E) / O(V²) | 19 | 196 |
| Strongly connected components | O(V + E) | O(V²) | O(V + E) / O(V²) | 38 | 392 |

Measured on `demo_large.txt` (V = 14, E = 19, start A, forest scope). For one traversal the list pays E = 19 checks (each adjacency list read once) while the matrix pays V² = 196 (each row scanned once). SCC runs two DFS passes, so both numbers double.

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
