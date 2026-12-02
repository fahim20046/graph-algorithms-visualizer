# Graph Explorer

An interactive visualiser for **BFS, DFS, topological sort and strongly connected
components**, built for a Data Structures course. Every graph algorithm is written by hand
in Python; the browser only draws the graph and replays the step-by-step event trace the
backend returns.

The code is split into **two folders**:

| folder | what it is | who wrote it |
|---|---|---|
| **`algorithms/`** | the graph algorithms and data structures — the part to read, explain and be marked on | written step by step in plain, student-style Python |
| **`ui/`** | the web app: server, JSON API, step-by-step animation, CLI, random graphs, speed chart | built with AI help |

The app does not contain its own copy of any algorithm: it calls the functions in
`algorithms/` and passes them a `log` function (`ui/tracer.py`) that records each step for
the animation. Without a `log`, the algorithms just compute the answer.

**Course rules this follows**

* **From scratch:** no `sorted()` / `.sort()`, `heapq`, `deque`, or built-in `dict` / `set` in
  `algorithms/`. `algorithms/data_structures.py` has our own `HashMap` (chaining, own hash
  function, doubles at load factor 0.75), `HashSet`, `Queue` (circular array), `MinHeap` and
  `merge_sort`. A test (`tests/test_ds.py`) reads every file in `algorithms/` and fails if one of
  those built-ins appears.
* **Big-O:** at the top of every file in `algorithms/`, and all together in
  [docs/COMPLEXITY.md](docs/COMPLEXITY.md).
* **Empirical check:** `python -m algorithms.complexity_check` (time vs input size, and hash-table
  probes vs load factor).
* **Tests:** 76 unit tests, including edge cases (empty graph, single vertex, self-loop,
  duplicate edge, isolated vertex, empty queue/heap, all keys in one hash bucket).

## Requirements

- **Python 3.10 or newer.** Nothing to install: only the standard library is used.
- Any modern browser. Works fully **offline** (no CDN, no internet).

## Run

```
python run.py
```

This starts a local server on `127.0.0.1` (first free port from 8765) and opens your browser.
Press `Ctrl+C` to stop. Use `python run.py --no-browser` to start the server without opening a tab.

## Put it online (Render, free)

1. Sign in at [render.com](https://render.com) with your GitHub account.
2. Click **New → Blueprint**, pick this repository and click **Apply**. Render reads
   `render.yaml` and starts the site (the first build takes a few minutes).
3. Your link looks like `https://graph-algorithms-visualizer.onrender.com`. Every `git push`
   updates it automatically.

How it works: Render sets the `PORT` environment variable. When `run.py` sees it, it starts in
**hosting mode**: it listens on `0.0.0.0:$PORT` (so visitors can reach it), does not open a
browser, and refuses graphs over 300 vertices / 3000 edges so one visitor cannot overload the
free server. Without `PORT`, `python run.py` behaves exactly as before (127.0.0.1 only).
On the free plan the site sleeps after about 15 minutes without visitors; the next visit takes
up to a minute to wake it.

## Tests

```
python -m unittest
```

## Empirical check (time vs input size, load factor)

```
python -m algorithms.complexity_check
```

Takes about 20 seconds. Times vary from run to run (other programs, memory); look at the overall trend. Doubling V should about double BFS time on a list and quadruple it on a
matrix; HashMap probes should follow 1 + α/2. See [docs/COMPLEXITY.md](docs/COMPLEXITY.md).

## Edge-case demo

`data/edge_cases.txt` packs the awkward cases into one graph: a self-loop `A→A`, a duplicate edge
`A B` (kept once, with a warning), an isolated vertex `D` and a sink `C`.

```
python -m ui.cli data/edge_cases.txt --algo dfs --start A
python -m ui.cli data/edge_cases.txt --algo topo --start A
python -m ui.cli data/edge_cases.txt --algo scc --start A
```

Expected: the self-loop is a **back** edge; topological sort is refused with cycle **A→A**;
there are **2** weakly connected components ({A, B, C}, {D}) and **4** SCCs; BFS from A reports D
as not reachable. In the app, pick `edge_cases` from **Load sample…**.

## Command line

```
python -m ui.cli data/dag.txt --algo dfs --start A --repr list --scope forest
python -m ui.cli data/directed_edge_types.txt --algo dfs --start A --trace
```

| option | values | default |
|---|---|---|
| `--algo` | `bfs`, `dfs`, `topo`, `scc` | `dfs` |
| `--start` | any vertex label | first vertex in natural order |
| `--repr` | `list`, `matrix` | `list` |
| `--scope` | `reachable`, `forest` | `forest` |
| `--trace` | print every event's explanation, one per line | off |

Topological sort and SCC always use the `forest` scope. Component counts always use `forest`.

## Extra tools

- **Random** (top bar): Python generates a random graph. Choose vertices, edges, directed or
  undirected, "everything reachable from A" (a random spanning tree is added first), "no cycles
  (DAG)" for topological sort, and an optional seed (same seed = same graph).
- **Speed chart** (top bar): runs BFS, DFS, Topo Sort or SCC on random graphs with
  V = 10, 25, 50, 100, 200, 400, once on the adjacency list and once on the matrix, and plots the
  edge checks. The list grows like V + E, the matrix like V² (for SCC both double: two passes).
  Hover the chart for exact numbers; the table also shows wall-clock milliseconds.
- **Shortest path** (after a BFS run): click any node, or a row of the "Shortest paths" table in
  the Results tab, to highlight the shortest path from the start. Vertices in other components
  are reported as not reachable.

## Keyboard shortcuts

| key | action |
|---|---|
| `←` / `→` | previous / next step |
| `Space` | play / pause |
| `Home` / `End` | first / last step |
| `R` | run the algorithm |
| `T` | toggle light / dark theme |
| `F` | fit graph to screen |
| `P` | presentation mode (bigger fonts, less chrome) |
| `E` | edit mode on / off |
| `?` | help overlay |
| `Esc` | close help / clear selection |
| `Delete` | remove the selected node or edge (edit mode) |

Mouse: wheel = zoom, drag background = pan, drag node = move it, `Alt`+click node = set start,
click a node after BFS = show its shortest path,
double-click empty space = add node (edit mode), `Shift`+drag node→node = add edge (edit mode).

## File format

```
# comments start with #
directed            # first non-comment line: "directed" or "undirected"
node A 120 80       # optional: declare a node (allows isolated nodes), optional x y
node E
A B                 # edge u v; a 3rd column (weight) is ignored with a warning
```

- Labels may use letters, digits, `_` and `-`.
- Errors report the **line number**, the offending text and a hint.
- Duplicate edges are kept once with a warning. Self-loops are allowed.
- Neighbours are always visited in **natural order**: numeric labels numerically, then other
  labels alphabetically.

## Project structure

```
pro 2/
  algorithms/               <- the algorithms (student-style, from scratch)
    data_structures.py      HashMap, HashSet, Queue, MinHeap, merge_sort (natural order)
    graph.py                read the edge-list file; AdjacencyList; AdjacencyMatrix
    traversal.py            BFS, shortest path, DFS (d/f times, 4 edge types), components
    topo_scc.py             topological sort (+ cycle), Kahn's algorithm, Kosaraju SCC
    complexity_check.py     time vs input size + hash-table load-factor experiment
  ui/                       <- the app (built with AI help)
    server.py               standard-library HTTP server (127.0.0.1 only)
    api.py                  calls the algorithms, returns JSON for the browser
    tracer.py               the log function that turns algorithm steps into animation frames
    pseudocode.py           pseudocode lines shown next to the animation
    cli.py                  command-line runner with --trace
    generate.py             random graph generator (Random button)
    benchmark.py            list vs matrix edge checks (Speed chart button)
    make_learn.py           regenerates LEARN.md from real program output
    web/                    index.html, css/, js/ (drawing, panels, player, editor, export)
  run.py                    starts the app (local mode, or hosting mode when PORT is set)
  render.yaml               settings for hosting on render.com
  requirements.txt          empty on purpose: standard library only
  data/                     sample graphs
  tests/                    unittest suite
  docs/COMPLEXITY.md        Big-O of every core operation + empirical results
  docs/LEARN_template.md    template for LEARN.md
  LEARN.md                  hand traces, complexity table, explanations, viva questions
```

## Samples

| file | what it shows |
|---|---|
| `undirected_components.txt` | 3 connected components: {1,2,3}, {4,5}, {6} |
| `directed_edge_types.txt` | every DFS edge type from A; SCCs {A,B,C}, {D}; topo sort rejected (cycle A→B→C→A) |
| `dag.txt` | DFS d/f A 1/6, C 2/5, E 3/4, B 7/10, D 8/9; topological order B, D, A, C, E |
| `undirected_cycle.txt` | an undirected cycle (back edge) plus a second component |
| `directed_sccs.txt` | 9 vertices, 3 SCCs |
| `edge_cases.txt` | self-loop, duplicate edge, isolated vertex, sink (see Edge-case demo) |
| `demo_large.txt` | 14 vertices, cycles, two weak components, all edge types |
