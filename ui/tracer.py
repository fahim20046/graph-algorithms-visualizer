"""Turns the `log(...)` calls of the algorithms into animation steps for the browser.

The algorithms in `algorithms/` do all the real work. Each one calls `log(name, ...)`
at interesting moments (a vertex discovered, an edge examined, ...). A Tracer is such
a log function: it keeps a mirror of what the algorithm is doing (colours, times,
queue, stack, ...), and at every call it stores an event with

    kind         what happened (discover, examine_edge, ...)
    pseudo_line  which pseudocode line to highlight
    explain      a sentence for the Step panel
    data         the vertices involved
    snapshot     a full copy of the state, so the UI can jump to any step

This file is part of the user interface layer, not of the algorithms.
"""

from __future__ import annotations

import copy

WHITE, GREY, BLACK = "WHITE", "GREY", "BLACK"

EVENT_KINDS = (
    "start_tree", "discover", "finish", "enqueue", "dequeue", "push_call",
    "pop_call", "examine_edge", "classify_edge", "set_distance", "emit_order",
    "scc_found", "cycle_found", "phase",
)


class Tracer:
    """A log function for one run of one algorithm ('bfs', 'dfs', 'topo' or 'scc')."""

    def __init__(self, algo: str, graph) -> None:
        self.algo = algo
        self.graph = graph
        self.reversed_graph = None           # set by Kosaraju once it builds G^T
        self.vertices = graph.vertices()
        self.arrow = "→" if graph.directed else "–"
        self.events: list[dict] = []
        self.state: dict = {}                # the objects shown in every snapshot
        if algo == "bfs":
            self.state.update(
                color={v: WHITE for v in self.vertices}, dist={v: None for v in self.vertices},
                parent={v: None for v in self.vertices}, queue=[], order=[], edge_classes=[],
                status={"current": None, "trees": 0})
        if algo == "topo":
            self.state.update(topo=[], cycle=[])
        if algo == "scc":
            self.state.update(sccs=[], view={"graph": "G", "pass": 1})

    # ------------------------------------------------------------ helpers

    def checks(self) -> int:
        total = self.graph.edge_checks
        if self.reversed_graph is not None:
            total += self.reversed_graph.edge_checks
        return total

    def emit(self, kind: str, line: str, explain: str, **data) -> None:
        snapshot = copy.deepcopy(self.state)
        snapshot["checks"] = self.checks()
        self.events.append({"kind": kind, "pseudo_line": line, "explain": explain,
                            "data": data, "snapshot": snapshot})

    def fresh_dfs_state(self) -> None:
        self.state.update(
            color={v: WHITE for v in self.vertices}, d={v: None for v in self.vertices},
            f={v: None for v in self.vertices}, parent={v: None for v in self.vertices},
            stack=[], order=[], edge_classes=[], status={"current": None, "trees": 0, "time": 0})

    def ensure_dfs_state(self) -> None:
        if "stack" not in self.state:
            self.fresh_dfs_state()

    def __call__(self, name: str, *args) -> None:
        handler = getattr(self, f"on_{name}")
        handler(*args)

    # ------------------------------------------------------------ shared / BFS + DFS

    def on_new_tree(self, root: str) -> None:
        if self.algo == "bfs":
            s = self.state
            s["status"]["current"] = None
            s["status"]["trees"] += 1
            self.emit("start_tree", "bfs-if",
                      f"{root} is still WHITE, so BFS tree #{s['status']['trees']} starts at {root}.", u=root)
            return
        self.ensure_dfs_state()
        status = self.state["status"]
        status["trees"] += 1
        self.emit("start_tree", "dfs-if",
                  f"{root} is still WHITE, so DFS tree #{status['trees']} starts at {root}.", u=root)

    def on_discover(self, v: str, via: str | None = None) -> None:
        s = self.state
        if self.algo != "bfs":
            s["status"]["time"] += 1
            s["d"][v] = s["status"]["time"]
            s["color"][v] = GREY
            s["order"].append(v)
            self.emit("discover", "dfs-discover",
                      f"Discover {v}: d[{v}] = {s['d'][v]} and colour it GREY (it is on the recursion "
                      f"stack now).", u=v)
            return
        s["color"][v] = GREY
        s["order"].append(v)
        if via is None:  # a BFS root
            s["dist"][v] = 0
            s["status"]["current"] = v
            self.emit("discover", "bfs-init",
                      f"Discover {v}: colour it GREY and set dist[{v}] = 0 (it is the root).", u=v)
            return
        s["parent"][v] = via
        s["edge_classes"].append({"u": via, "v": v, "cls": "tree"})
        self.emit("discover", "bfs-discover",
                  f"Discover {v} through tree edge {via}{self.arrow}{v}: colour GREY, "
                  f"parent[{v}] = {via}.", u=via, v=v)

    def on_examine(self, u: str, v: str) -> None:
        if self.algo == "bfs":
            self.emit("examine_edge", "bfs-for",
                      f"Examining {u}{self.arrow}{v}: {v} is WHITE, so we have found it for the "
                      f"first time.", u=u, v=v)
            return
        self.emit("examine_edge", "dfs-for",
                  f"Examining {u}{self.arrow}{v}: check the colour of {v}.", u=u, v=v)

    def on_finish(self, u: str) -> None:
        s = self.state
        s["color"][u] = BLACK
        if self.algo == "bfs":
            self.emit("finish", "bfs-finish",
                      f"Every neighbour of {u} has been examined: colour {u} BLACK.", u=u)
            return
        s["status"]["time"] += 1
        s["f"][u] = s["status"]["time"]
        self.emit("finish", "dfs-finish",
                  f"All neighbours of {u} are done: colour {u} BLACK and set f[{u}] = {s['f'][u]}.", u=u)
        if self.algo == "topo":  # topological order = decreasing finish time
            s["topo"].insert(0, u)
            self.emit("emit_order", "topo-prepend",
                      f"{u} finished at time {s['f'][u]} → insert it at the front: "
                      f"order = [{', '.join(s['topo'])}].", u=u)

    # ------------------------------------------------------------ BFS only

    def on_enqueue(self, v: str, via: str | None = None) -> None:
        queue = self.state["queue"]
        queue.append(v)
        if via is None:
            self.emit("enqueue", "bfs-init", f"Enqueue {v}. Queue = [{', '.join(queue)}].", u=v)
        else:
            self.emit("enqueue", "bfs-enqueue",
                      f"Enqueue {v} at the back. Queue = [{', '.join(queue)}].", u=via, v=v)

    def on_dequeue(self, u: str) -> None:
        self.state["queue"].pop(0)
        self.state["status"]["current"] = u
        self.emit("dequeue", "bfs-dequeue",
                  f"Dequeue {u} from the front of the queue and scan its neighbours.", u=u)

    def on_already_seen(self, u: str, v: str) -> None:
        colour = self.state["color"][v]
        self.emit("examine_edge", "bfs-white",
                  f"Examining {u}{self.arrow}{v}: {v} is {colour} (already discovered), "
                  f"so nothing to do.", u=u, v=v)

    def on_distance(self, v: str, u: str) -> None:
        dist = self.state["dist"]
        dist[v] = dist[u] + 1
        self.emit("set_distance", "bfs-dist",
                  f"dist[{v}] = dist[{u}] + 1 = {dist[v]} — the shortest number of edges "
                  f"from the root.", u=u, v=v)

    # ------------------------------------------------------------ DFS only

    def on_dfs_start(self) -> None:
        self.emit("phase", "dfs-start", "Start DFS: every vertex is WHITE and the clock is 0.")

    def on_call(self, u: str) -> None:
        self.state["stack"].append(u)
        self.state["status"]["current"] = u
        self.emit("push_call", "dfs-visit", f"Call DFS-VISIT({u}): push {u} onto the call stack.", u=u)

    def on_return(self, u: str) -> None:
        stack = self.state["stack"]
        stack.pop()
        self.state["status"]["current"] = stack[-1] if stack else None
        back_to = f"back in DFS-VISIT({stack[-1]})" if stack else "back in the main loop"
        self.emit("pop_call", "dfs-tree" if stack else "dfs-loop",
                  f"Return from DFS-VISIT({u}): pop {u}; {back_to}.", u=u)

    def on_skip_parent(self, u: str, v: str) -> None:
        self.emit("examine_edge", "dfs-parent",
                  f"Examining {u}–{v}: {v} is {u}'s parent, i.e. the tree edge we "
                  f"arrived on, so skip it.", u=u, v=v)

    def on_skip_black(self, u: str, v: str) -> None:
        self.emit("examine_edge", "dfs-black",
                  f"Examining {u}–{v}: {v} is BLACK, so this edge was already "
                  f"classified as a back edge from {v}'s side; skip it.", u=u, v=v)

    def on_edge(self, u: str, v: str, cls: str) -> None:
        s = self.state
        d = s["d"]
        if cls == "tree":
            s["parent"][v] = u
            line, reason = "dfs-tree", (f"{v} is WHITE (undiscovered) → TREE edge; parent[{v}] = {u}, "
                                        f"recurse into {v}.")
        elif cls == "back":
            line = "dfs-back"
            if u == v:
                reason = f"it is a self-loop and {u} is GREY → BACK edge, a cycle of length 1."
            else:
                reason = f"{v} is GREY (still on the recursion stack) → BACK edge, so the graph has a cycle."
        elif cls == "forward":
            line, reason = "dfs-forward", (f"{v} is BLACK and d[{u}] = {d[u]} < d[{v}] = {d[v]} → FORWARD "
                                           f"edge ({v} is a descendant already finished).")
        else:
            line, reason = "dfs-cross", (f"{v} is BLACK and d[{u}] = {d[u]} > d[{v}] = {d[v]} → CROSS edge "
                                         f"({v} is in a finished, unrelated part of the forest).")
        s["edge_classes"].append({"u": u, "v": v, "cls": cls})
        self.emit("classify_edge", line, f"Examining {u}{self.arrow}{v}: {reason}", u=u, v=v, cls=cls)

    # ------------------------------------------------------------ topological sort

    def on_topo_start(self) -> None:
        self.emit("phase", "topo-dfs",
                  "Run DFS over the whole forest; each vertex goes to the front of the order "
                  "when it finishes.")

    def on_cycle(self, u: str, v: str, cycle: list[str]) -> None:
        self.ensure_dfs_state()
        self.state["cycle"].extend(cycle)
        self.state["topo"].clear()  # there is no valid order, so do not show a misleading one
        self.emit("cycle_found", "topo-check",
                  f"Back edge {u}→{v} closes the cycle {'→'.join(cycle)}, so the graph is NOT a DAG "
                  f"and has no topological order.", u=u, v=v)

    def on_topo_done(self, order: list[str]) -> None:
        self.ensure_dfs_state()
        self.emit("phase", "topo-return",
                  f"No back edges, so the graph is a DAG. Topological order (decreasing finish "
                  f"time): {', '.join(order)}.")

    # ------------------------------------------------------------ Kosaraju

    def on_scc_pass1(self) -> None:
        self.emit("phase", "scc-pass1",
                  "Kosaraju pass 1: DFS on G over the whole forest to record finish times.")

    def on_scc_transpose(self, roots: list[str], reversed_graph) -> None:
        self.ensure_dfs_state()
        self.reversed_graph = reversed_graph
        self.state["view"]["graph"] = "GT"
        self.emit("phase", "scc-transpose",
                  f"Pass 1 done. Build G^T by reversing every edge. Pass 2 tries roots in "
                  f"decreasing finish time: {', '.join(roots)}.")

    def on_scc_pass2(self) -> None:
        self.emit("phase", "scc-pass2",
                  "Kosaraju pass 2: DFS on G^T, choosing roots in decreasing pass-1 finish time.")
        # From the next event on, the snapshot shows pass 2's fresh (all WHITE) colours.
        self.state["view"]["pass"] = 2
        self.fresh_dfs_state()

    def on_scc_found(self, component: list[str], root: str) -> None:
        sccs = self.state["sccs"]
        sccs.append(list(component))
        self.emit("scc_found", "scc-tree",
                  f"The pass-2 tree rooted at {root} cannot leave its SCC, so "
                  f"SCC #{len(sccs)} = {{{', '.join(component)}}}.", members=list(component))
