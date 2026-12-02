"""Unit tests for the data structures in algorithms/, plus a 'from scratch' guard."""

import ast
import os
import random
import unittest

from algorithms.complexity_check import load_factor_test
from algorithms.data_structures import (HashMap, HashSet, MinHeap, Queue, comes_before,
                                        merge_sort, my_hash, reverse_list)
from algorithms.topo_scc import find_cycle, kahn_topological_sort, strongly_connected_components
from algorithms.graph import AdjacencyList, AdjacencyMatrix
from algorithms.traversal import DFS, bfs, connected_components, shortest_path
from ui import api
from tests.helpers import sample_text

ALGO_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "algorithms")


class HashMapTests(unittest.TestCase):
    def test_put_get_overwrite_contains(self):
        m = HashMap()
        m.put("A", 1)
        m.put("A", 2)
        self.assertEqual(m.get("A"), 2)
        self.assertEqual(m["A"], 2)
        self.assertTrue(m.contains("A"))
        self.assertFalse(m.contains("B"))
        self.assertEqual(m.size(), 1)

    def test_missing_key(self):  # edge case
        m = HashMap()
        self.assertIsNone(m.get("nope"))
        self.assertEqual(m.get("nope", 5), 5)
        with self.assertRaises(KeyError):
            m["nope"]

    def test_resize_keeps_every_key(self):
        m = HashMap(capacity=2)
        for i in range(1000):
            m.put("k" + str(i), i)
        for i in range(1000):
            self.assertEqual(m.get("k" + str(i)), i)
        self.assertLessEqual(m.load_factor(), 0.75)
        self.assertEqual(len(m.keys()), 1000)

    def test_everything_in_one_bucket(self):  # edge case: worst case, one long chain
        m = HashMap(capacity=1, can_resize=False)
        for i in range(50):
            m.put(i, i * i)
        for i in range(50):
            self.assertEqual(m.get(i), i * i)

    def test_tuple_keys_and_hash(self):
        m = HashMap()
        m[("A", "B")] = 1
        self.assertIn(("A", "B"), m)
        self.assertNotIn(("B", "A"), m)
        self.assertEqual(my_hash("AB"), my_hash("AB"))
        self.assertNotEqual(my_hash("AB"), my_hash("BA"))

    def test_hash_set(self):
        s = HashSet()
        for item in ["x", "y", "x"]:
            s.add(item)
        self.assertEqual(len(s), 2)
        self.assertTrue(s.contains("y"))
        self.assertFalse(s.contains("z"))


class QueueTests(unittest.TestCase):
    def test_fifo_with_growth_and_wraparound(self):
        q = Queue(capacity=2)
        expected = []
        for i in range(20):
            q.enqueue(i)
            expected.append(i)
            if i % 3 == 0:  # dequeue sometimes, so the front moves and wraps around
                self.assertEqual(q.dequeue(), expected.pop(0))
        self.assertEqual(q.to_list(), expected)
        while not q.is_empty():
            self.assertEqual(q.dequeue(), expected.pop(0))

    def test_empty_queue(self):  # edge case
        q = Queue()
        self.assertTrue(q.is_empty())
        with self.assertRaises(IndexError):
            q.dequeue()


class HeapAndSortTests(unittest.TestCase):
    def test_heap_gives_natural_order(self):
        labels = ["10", "B", "2", "A", "1", "C", "3"]
        heap = MinHeap()
        for x in labels:
            heap.push(x)
        out = []
        while not heap.is_empty():
            out.append(heap.pop())
        self.assertEqual(out, ["1", "2", "3", "10", "A", "B", "C"])

    def test_empty_heap(self):  # edge case
        with self.assertRaises(IndexError):
            MinHeap().pop()

    def test_merge_sort(self):
        rng = random.Random(5)
        for n in (0, 1, 2, 7, 100):  # includes the empty list and one item
            items = [str(rng.randint(0, 50)) for _ in range(n)]
            result = merge_sort(items)
            self.assertEqual(len(result), n)
            for i in range(len(result) - 1):
                self.assertFalse(comes_before(result[i + 1], result[i]))
        self.assertEqual(merge_sort(["10", "B", "2", "A", "1"]), ["1", "2", "10", "A", "B"])
        self.assertEqual(merge_sort(["3", "3", "3"]), ["3", "3", "3"])  # duplicates

    def test_reverse_list(self):
        self.assertEqual(reverse_list([1, 2, 3]), [3, 2, 1])
        self.assertEqual(reverse_list([]), [])


class AlgorithmTests(unittest.TestCase):
    """The algorithms called directly, without the UI."""

    def setUp(self):
        edges = [("A", "B"), ("B", "C"), ("A", "C"), ("C", "A"), ("D", "B")]
        self.graphs = [AdjacencyList(True, ["A", "B", "C", "D"], edges),
                       AdjacencyMatrix(True, ["A", "B", "C", "D"], edges)]

    def test_dfs_times_and_all_four_edge_types(self):
        for graph in self.graphs:
            search = DFS(graph)
            search.run(["A", "B", "C", "D"])
            self.assertEqual([search.d[v] for v in "ABCD"], [1, 2, 3, 7])
            self.assertEqual([search.f[v] for v in "ABCD"], [6, 5, 4, 8])
            self.assertEqual(search.edges_of_type("tree"), [("A", "B"), ("B", "C")])
            self.assertEqual(search.edges_of_type("back"), [("C", "A")])
            self.assertEqual(search.edges_of_type("forward"), [("A", "C")])
            self.assertEqual(search.edges_of_type("cross"), [("D", "B")])

    def test_bfs_and_shortest_path(self):
        graph = AdjacencyList(False, ["1", "2", "3", "4"], [("1", "2"), ("2", "3")])
        order, dist, parent, tree_edges, trees = bfs(graph, "1")
        self.assertEqual(order, ["1", "2", "3", "4"])
        self.assertEqual(dist["3"], 2)
        self.assertEqual(trees, 2)
        self.assertEqual(shortest_path(parent, "3", "1"), ["1", "2", "3"])
        self.assertIsNone(shortest_path(parent, "4", "1"))  # edge case: unreachable

    def test_components_scc_kahn_cycle(self):
        graph = self.graphs[0]
        self.assertEqual(connected_components(graph), [["A", "B", "C", "D"]])
        sccs, first, second = strongly_connected_components(graph, "A")
        self.assertEqual(sccs, [["D"], ["A", "B", "C"]])
        self.assertIsNone(kahn_topological_sort(graph))  # it has a cycle
        search = DFS(graph)
        search.run(["A"])
        self.assertEqual(find_cycle(search.parent, "C", "A"), ["A", "B", "C", "A"])

    def test_edge_checks_list_vs_matrix(self):
        for graph in self.graphs:
            DFS(graph).run(graph.vertices())
        self.assertEqual(self.graphs[0].edge_checks, 5)    # E
        self.assertEqual(self.graphs[1].edge_checks, 16)   # V * V


class FromScratchGuard(unittest.TestCase):
    def test_algorithms_use_no_builtin_dict_set_sort_heap_or_deque(self):
        """Parse every file in algorithms/ and look at real code (not comments)."""
        banned_calls = ("sorted", "set", "frozenset", "dict", "deque")
        banned_modules = ("heapq", "collections", "bisect")
        for name in os.listdir(ALGO_DIR):
            if not name.endswith(".py"):
                continue
            with open(os.path.join(ALGO_DIR, name), encoding="utf-8") as handle:
                tree = ast.parse(handle.read())
            hits = []
            for node in ast.walk(tree):
                if isinstance(node, ast.Call):
                    func = node.func
                    if isinstance(func, ast.Name) and func.id in banned_calls:
                        hits.append(f"line {node.lineno}: {func.id}()")
                    if isinstance(func, ast.Attribute) and func.attr == "sort":
                        hits.append(f"line {node.lineno}: .sort()")
                if isinstance(node, (ast.Dict, ast.DictComp, ast.Set, ast.SetComp)):
                    hits.append(f"line {node.lineno}: built-in dict/set literal")
                if isinstance(node, ast.Import):
                    hits += [f"line {node.lineno}: import {a.name}" for a in node.names
                             if a.name in banned_modules]
                if isinstance(node, ast.ImportFrom) and node.module in banned_modules:
                    hits.append(f"line {node.lineno}: from {node.module}")
            self.assertEqual(hits, [], f"algorithms/{name} uses a built-in")


class EdgeCaseGraphTests(unittest.TestCase):
    def test_edge_cases_sample(self):
        text = sample_text("edge_cases.txt")
        dfs = api.run_algorithm(text, "dfs", "A")
        self.assertIn(["A", "A"], dfs["summary"]["edge_classes"]["back"])  # self-loop
        self.assertEqual(dfs["summary"]["trees"], 2)                        # A's tree + D
        self.assertTrue(any("duplicate edge" in w for w in dfs["warnings"]))
        self.assertEqual(dfs["stats"]["E"], 3)                              # duplicate kept once
        topo = api.run_algorithm(text, "topo", "A")["summary"]
        self.assertFalse(topo["is_dag"])
        self.assertEqual(topo["cycle"], ["A", "A"])
        self.assertEqual(api.run_algorithm(text, "scc", "A")["summary"]["scc_count"], 4)
        self.assertIsNone(api.run_algorithm(text, "bfs", "A")["summary"]["paths"]["D"])

    def test_empty_and_single_vertex_graphs(self):
        empty = api.run_algorithm("directed\n", "dfs")
        self.assertTrue(empty["ok"])
        self.assertEqual(empty["summary"]["order"], [])
        single = api.run_algorithm("undirected\nnode X\n", "bfs")
        self.assertEqual(single["summary"]["order"], ["X"])
        self.assertEqual(single["summary"]["components"]["count"], 1)


class ComplexityCheckSmokeTest(unittest.TestCase):
    def test_probes_grow_with_load_factor(self):
        rows = load_factor_test(n=2000, alphas=(0.5, 4.0))
        self.assertLess(rows[0][1], rows[1][1])
        self.assertLess(rows[0][1], 2.0)


if __name__ == "__main__":
    unittest.main()
