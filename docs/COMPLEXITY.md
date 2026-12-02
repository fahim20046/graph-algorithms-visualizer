# Complexity of every core operation

V = number of vertices, E = number of edges, deg(u) = out-degree of u, n = number of items.
HashMap lookups are O(1) on average and O(n) in the worst case (every key in one bucket), so the
graph bounds below are average-case bounds.

## 1. Data structures written from scratch (`algorithms/data_structures.py`)

| structure | operation | time | space | how |
|---|---|---|---|---|
| `HashMap` | `put`, `get`, `contains` | O(1) average, O(n) worst | O(n) | separate chaining, own polynomial string hash (`my_hash`) |
| `HashMap` | `resize` | O(n), **amortised O(1)** per put | | number of buckets doubles when load factor > 0.75 |
| `HashSet` | `add`, `contains` | O(1) average | O(n) | a HashMap whose values are ignored |
| `Queue` | `enqueue`, `dequeue` | O(1) amortised | O(n) | circular array that doubles when full |
| `MinHeap` | `push`, `pop` | O(log n) | O(n) | binary heap in a list, sift up / sift down |
| `merge_sort` | sort n labels | O(n log n), stable | O(n) | split, sort both halves, merge |
| `reverse_list` | reverse n items | O(n) | O(n) | copy from the back |

## 2. Graph representations (`algorithms/graph.py`)

| operation | adjacency list | adjacency matrix |
|---|---|---|
| `read_graph` (parse the file) | O(lines) | O(lines) |
| build | O(V log V + E log E) | O(V log V + V²) |
| `neighbors(u)` | O(deg(u)) | O(V) (scan the whole row) |
| `has_edge(u, v)` | O(deg(u)) | O(1) |
| `reversed()` (Gᵀ) | O(V log V + E log E) | O(V log V + V²) |
| memory | O(V + E) | O(V²) |

The `log` terms come from sorting vertices and neighbour lists into natural order once, with our
merge sort, when the graph is built.

## 3. Algorithms (`algorithms/traversal.py`, `algorithms/topo_scc.py`)

| algorithm | list | matrix | extra space |
|---|---|---|---|
| `bfs` (distances, parents) | O(V + E) | O(V²) | O(V) |
| `shortest_path` to one vertex (from BFS parents) | O(V) | O(V) | O(V) |
| `DFS` (d/f times, edge types) | O(V + E) | O(V²) | O(V) incl. recursion |
| `connected_components` | O(V + E) | O(V²) | O(V) |
| `topological_sort` (DFS, then reverse the finish order) | O(V + E) | O(V²) | O(V) |
| `find_cycle` from a back edge | O(V) | O(V) | O(V) |
| `kahn_topological_sort` (MinHeap) | O(V log V + E) | O(V² + V log V) | O(V) |
| `strongly_connected_components` (Kosaraju: DFS on G, build Gᵀ, DFS on Gᵀ) | O(V + E) + building Gᵀ | O(V²) | O(V + E) / O(V²) |

Kosaraju needs the vertices in **decreasing finish time**. We do not sort for that: the DFS
already records the order in which vertices finish, so we simply reverse that list (O(V)).

## 4. Two O(V²) traps found by the empirical check

1. **`list.insert(0, x)`** shifts every element, so putting each finished vertex at the front of
   a list makes topological sort O(V²). The algorithm instead appends to `finish_order` (O(1))
   and reverses the list once at the end (O(V)).
2. **Explanation text for the animation.** Writing "Queue = [A, B, C, …]" into every step costs
   O(V) per step. The algorithms therefore never build that text: they only call `log(...)`.
   The text and the state snapshots are made in `ui/tracer.py`, and only when the app asks for an
   animation. Benchmarks and the complexity check run without a log, so they measure the
   algorithm alone.

## 5. Empirical check

Run `python -m algorithms.complexity_check` (about 20 seconds). Exact times depend on the
computer and vary between runs; look at the overall trend. Example from one run:

| test | what to look for | observed |
|---|---|---|
| BFS, list, V = 1000 → 16000 (E = 2V) | doubling V ≈ doubles the time | 2.1×, 1.7×, 3.9×, 1.7× (16× more vertices → 24× the time) |
| BFS, matrix, V = 250 → 2000 | doubling V ≈ 4× the time | 3.3×, 3.2×, 4.5× |
| merge sort, n = 1000 → 64000 | time / (n log₂ n) stays about flat | 1311, 1394, 1562, 1505 ns |
| HashMap, load factor α = 0.25 → 4 | probes ≈ 1 + α/2 | 1.04, 1.32, 1.53, 2.17, 2.63 (theory 1.12, 1.25, 1.50, 2.00, 3.00) |
