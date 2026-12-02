# BFS, DFS (with edge types), shortest paths and connected components.
#
# Every function takes an optional `log` function. Normally it does nothing.
# The visualiser (ui/tracer.py) passes its own log function so it can draw each step.
#
#                     adjacency list   adjacency matrix
#   BFS               O(V + E)         O(V^2)
#   DFS               O(V + E)         O(V^2)
#   components        O(V + E)         O(V^2)
#   shortest_path     O(V)             O(V)
# (HashMap lookups are O(1) on average, so these are average-case bounds.)

import sys

from algorithms.data_structures import HashMap, Queue, merge_sort
from algorithms.graph import root_order

# DFS is recursive. Python stops at 1000 nested calls by default, so we allow more.
sys.setrecursionlimit(5000)

WHITE = "WHITE"   # not discovered yet
GREY = "GREY"     # discovered, still being processed
BLACK = "BLACK"   # finished


def no_log(*args):
    pass


# ---------------------------------------------------------------- BFS

def bfs(graph, start=None, scope="forest", log=no_log):
    # Breadth-first search: visit the start, then all its neighbours, then their neighbours...
    # A FIFO queue makes sure we handle vertices in order of distance, so the first time
    # we reach a vertex is along a shortest path (fewest edges).
    color = HashMap()
    dist = HashMap()
    parent = HashMap()
    for v in graph.vertices():
        color[v] = WHITE
        dist[v] = None
        parent[v] = None

    order = []          # the order vertices were discovered
    tree_edges = []
    trees = 0
    queue = Queue()

    for s in root_order(graph.vertices(), start, scope):
        if color[s] != WHITE:
            continue
        trees += 1
        log("new_tree", s)

        color[s] = GREY
        dist[s] = 0
        order.append(s)
        log("discover", s)
        queue.enqueue(s)
        log("enqueue", s)

        while not queue.is_empty():
            u = queue.dequeue()
            log("dequeue", u)
            for v in graph.neighbors(u):
                if color[v] != WHITE:
                    log("already_seen", u, v)
                    continue
                log("examine", u, v)
                color[v] = GREY            # found v for the first time
                parent[v] = u
                order.append(v)
                tree_edges.append((u, v))
                log("discover", v, u)
                dist[v] = dist[u] + 1
                log("distance", v, u)
                queue.enqueue(v)
                log("enqueue", v, u)
            color[u] = BLACK               # all neighbours of u are done
            log("finish", u)

    return order, dist, parent, tree_edges, trees


def shortest_path(parent, target, start):
    # Follow the BFS parents from target back to start, then reverse.
    # Returns None if target is not in the start's BFS tree (not reachable).
    path = [target]
    while parent[path[-1]] is not None:
        path.append(parent[path[-1]])
    if path[-1] != start:
        return None
    reversed_path = []
    for i in range(len(path) - 1, -1, -1):
        reversed_path.append(path[i])
    return reversed_path


# ---------------------------------------------------------------- DFS

class DFS:
    # Depth-first search: go as deep as possible, then backtrack.
    # d[u] = time u was discovered, f[u] = time u finished.
    # When we look at an edge u -> v, the colour of v tells us the edge type:
    #   WHITE -> tree edge (we go into v)
    #   GREY  -> back edge (v is an ancestor still on the stack: there is a cycle)
    #   BLACK -> forward edge if d[u] < d[v], otherwise cross edge
    # In an undirected graph only tree and back edges exist: we skip the edge back to the
    # parent, and edges to BLACK vertices (they were already counted from the other side).

    def __init__(self, graph, log=no_log):
        self.graph = graph
        self.log = log
        self.color = HashMap()
        self.d = HashMap()
        self.f = HashMap()
        self.parent = HashMap()
        for v in graph.vertices():
            self.color[v] = WHITE
            self.d[v] = None
            self.f[v] = None
            self.parent[v] = None
        self.time = 0
        self.order = []          # discovery order
        self.finish_order = []   # the order vertices finished
        self.edge_types = []     # list of (u, v, type)
        self.trees = []          # the vertices of each DFS tree

    def run(self, roots):
        for r in roots:
            if self.color[r] == WHITE:
                self.trees.append(self.run_from(r))

    def run_from(self, root):
        # Start a new DFS tree at root and return the vertices in it.
        self.log("new_tree", root)
        tree = []
        self.visit(root, tree)
        return tree

    def visit(self, u, tree):
        self.log("call", u)
        self.time += 1
        self.d[u] = self.time
        self.color[u] = GREY
        self.order.append(u)
        tree.append(u)
        self.log("discover", u)

        for v in self.graph.neighbors(u):
            if not self.graph.directed and v == self.parent[u]:
                self.log("skip_parent", u, v)      # the tree edge we came in on
                continue
            if not self.graph.directed and self.color[v] == BLACK:
                self.log("skip_black", u, v)       # already classified from v's side
                continue

            self.log("examine", u, v)
            if self.color[v] == WHITE:
                self.parent[v] = u
                self.add_edge(u, v, "tree")
                self.visit(v, tree)
            elif self.color[v] == GREY:
                self.add_edge(u, v, "back")
            elif self.d[u] < self.d[v]:
                self.add_edge(u, v, "forward")
            else:
                self.add_edge(u, v, "cross")

        self.color[u] = BLACK
        self.time += 1
        self.f[u] = self.time
        self.finish_order.append(u)
        self.log("finish", u)
        self.log("return", u)

    def add_edge(self, u, v, kind):
        self.edge_types.append((u, v, kind))
        self.log("edge", u, v, kind)

    def edges_of_type(self, kind):
        result = []
        for (u, v, k) in self.edge_types:
            if k == kind:
                result.append((u, v))
        return result


def dfs(graph, start=None, scope="forest", log=no_log):
    log("dfs_start")
    search = DFS(graph, log)
    search.run(root_order(graph.vertices(), start, scope))
    return search


# ---------------------------------------------------------------- components

def connected_components(graph, start=None):
    # Each DFS tree of the whole forest is one connected component.
    # For a directed graph we ignore the directions first ("weakly connected").
    if graph.directed:
        graph = graph.as_undirected()
    search = DFS(graph)
    search.run(root_order(graph.vertices(), start, "forest"))
    components = []
    for tree in search.trees:
        components.append(merge_sort(tree))
    return components
