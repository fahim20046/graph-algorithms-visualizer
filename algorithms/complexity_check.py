# A small experiment to check the Big-O claims with real timings.
# Run it with:   python -m algorithms.complexity_check
#
# 1) Time vs input size: when V doubles, BFS on an adjacency list should take about 2x
#    longer (O(V + E)) and BFS on an adjacency matrix about 4x longer (O(V^2)).
#    Our merge sort should grow like n log n.
# 2) Load factor: in a hash table with chaining, a successful search looks at about
#    1 + alpha/2 entries, where alpha = number of keys / number of buckets.

import random
import time

from algorithms.data_structures import HashMap, merge_sort
from algorithms.graph import AdjacencyList, AdjacencyMatrix
from algorithms.traversal import bfs


def random_edges(n, m, seed):
    rng = random.Random(seed)
    vertices = []
    for i in range(1, n + 1):
        vertices.append(str(i))
    edges = []
    while len(edges) < m:
        u = rng.randint(1, n)
        v = rng.randint(1, n)
        if u != v:
            edges.append((str(u), str(v)))
    return vertices, edges


def best_time(function, repeats=3):
    # Run a few times and keep the fastest run (less noise from other programs).
    best = None
    for i in range(repeats):
        t0 = time.perf_counter()
        function()
        t1 = time.perf_counter()
        if best is None or t1 - t0 < best:
            best = t1 - t0
    return best * 1000      # milliseconds


def time_bfs(graph_class, sizes):
    rows = []
    for n in sizes:
        vertices, edges = random_edges(n, 2 * n, seed=n)
        graph = graph_class(True, vertices, edges)
        ms = best_time(lambda: bfs(graph))
        rows.append((n, 2 * n, ms))
    return rows


def time_merge_sort(sizes):
    rows = []
    rng = random.Random(1)
    for n in sizes:
        items = []
        for i in range(n):
            items.append(str(rng.randint(0, 10 * n)))
        ms = best_time(lambda: merge_sort(items))
        rows.append((n, ms))
    return rows


def load_factor_test(n=20000, alphas=(0.25, 0.5, 1.0, 2.0, 4.0)):
    # Fill a table WITHOUT resizing so we control the load factor, then search every key.
    rows = []
    for alpha in alphas:
        table = HashMap(capacity=round(n / alpha), can_resize=False)
        for i in range(n):
            table.put("v" + str(i), True)
        table.probes = 0
        for i in range(n):
            table.contains("v" + str(i))
        measured = table.probes / n
        rows.append((table.load_factor(), measured, 1 + table.load_factor() / 2))
    return rows


def print_growth(title, rows):
    print(title)
    print(f"{'V':>7} {'E':>7} {'ms':>9} {'x previous':>11}")
    previous = None
    for (n, m, ms) in rows:
        growth = "-" if previous is None else f"{ms / previous:.1f}x"
        print(f"{n:>7} {m:>7} {ms:>9.2f} {growth:>11}")
        previous = ms
    print()


def main():
    print("Times depend on the computer; look at how they GROW.\n")
    print_growth("BFS, adjacency list (O(V + E)): doubling V should about double the time",
                 time_bfs(AdjacencyList, [1000, 2000, 4000, 8000, 16000]))
    print_growth("BFS, adjacency matrix (O(V^2)): doubling V should about quadruple the time",
                 time_bfs(AdjacencyMatrix, [250, 500, 1000, 2000]))

    print("Merge sort (O(n log n)): time / (n log2 n) should stay about the same")
    print(f"{'n':>7} {'ms':>9} {'ns per n log n':>15}")
    import math
    for (n, ms) in time_merge_sort([1000, 4000, 16000, 64000]):
        print(f"{n:>7} {ms:>9.2f} {ms * 1e6 / (n * math.log2(n)):>15.1f}")
    print()

    print("HashMap, 20000 keys, no resizing: entries looked at per successful search")
    print(f"{'alpha':>7} {'measured':>9} {'1 + alpha/2':>12}")
    for (alpha, measured, theory) in load_factor_test():
        print(f"{alpha:>7.2f} {measured:>9.2f} {theory:>12.2f}")
    print("\nOur HashMap doubles when alpha > 0.75, so searches stay O(1) on average.")


if __name__ == "__main__":
    main()
