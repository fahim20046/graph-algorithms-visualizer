# Topological sort and strongly connected components (Kosaraju).
#
#                                 adjacency list      adjacency matrix
#   topological_sort (DFS)        O(V + E)            O(V^2)
#   kahn_topological_sort         O(V log V + E)      O(V^2)
#   strongly_connected_components O(V + E) + build G^T O(V^2)

from algorithms.data_structures import HashMap, MinHeap, merge_sort, reverse_list
from algorithms.graph import root_order
from algorithms.traversal import DFS, WHITE, no_log


def find_cycle(parent, u, v):
    # u -> v is a back edge, so v is an ancestor of u.
    # Walk up the parents from u until we reach v; that path plus the edge u -> v is a cycle.
    path = [u]
    node = u
    while node != v:
        node = parent[node]
        path.append(node)
    cycle = reverse_list(path)    # now v ... u
    cycle.append(v)               # and back to v
    return cycle


def topological_sort(graph, start=None, log=no_log):
    # Run DFS on the whole graph. In a DAG every edge u -> v has f[v] < f[u],
    # so listing vertices by DECREASING finish time puts every u before its v.
    # If DFS finds a back edge there is a cycle and no order exists.
    if not graph.directed:
        raise ValueError("Topological sort is only defined for directed graphs (DAGs).")

    log("topo_start")
    search = DFS(graph, log)
    search.run(root_order(graph.vertices(), start, "forest"))

    back_edges = search.edges_of_type("back")
    if len(back_edges) > 0:
        u, v = back_edges[0]
        cycle = find_cycle(search.parent, u, v)
        log("cycle", u, v, cycle)
        return None, cycle, search

    order = reverse_list(search.finish_order)     # decreasing finish time
    log("topo_done", order)
    return order, None, search


def kahn_topological_sort(graph):
    # Second method (used to check the first one in the tests):
    # repeatedly take a vertex with no incoming edges (smallest label first).
    indegree = HashMap()
    for v in graph.vertices():
        indegree[v] = 0
    for u in graph.vertices():
        for v in graph.neighbors(u):
            indegree[v] = indegree[v] + 1

    ready = MinHeap()
    for v in graph.vertices():
        if indegree[v] == 0:
            ready.push(v)

    order = []
    while not ready.is_empty():
        u = ready.pop()
        order.append(u)
        for v in graph.neighbors(u):
            indegree[v] = indegree[v] - 1
            if indegree[v] == 0:
                ready.push(v)

    if len(order) != len(graph.vertices()):
        return None          # some vertices are on a cycle
    return order


def strongly_connected_components(graph, start=None, log=no_log):
    # Kosaraju's algorithm:
    #   1. DFS on G to get finish times.
    #   2. Reverse every edge (G^T).
    #   3. DFS on G^T, starting roots in decreasing finish time. Each tree is one SCC.
    # Why it works: the vertex that finished last is in a "source" SCC. In G^T that SCC
    # has no edges leading out to unvisited SCCs, so the DFS cannot leave it.
    if not graph.directed:
        raise ValueError("Strongly connected components are only defined for directed graphs.")

    log("scc_pass1")
    first = DFS(graph, log)
    first.run(root_order(graph.vertices(), start, "forest"))

    roots = reverse_list(first.finish_order)      # decreasing finish time
    reversed_graph = graph.reversed()
    log("scc_transpose", roots, reversed_graph)

    log("scc_pass2")
    second = DFS(reversed_graph, log)
    sccs = []
    for r in roots:
        if second.color[r] == WHITE:
            tree = second.run_from(r)
            second.trees.append(tree)
            component = merge_sort(tree)
            sccs.append(component)
            log("scc_found", component, tree[0])
    return sccs, first, second
