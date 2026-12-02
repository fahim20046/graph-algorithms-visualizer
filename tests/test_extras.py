"""Tests for the random generator, the list-vs-matrix benchmark and BFS shortest paths."""

import unittest

from ui import api
from ui.benchmark import run_benchmark
from algorithms.traversal import bfs
from ui.generate import max_edges, random_graph
from algorithms.graph import make_graph as build_graph
from algorithms.graph import read_graph as parse_text
from algorithms.topo_scc import kahn_topological_sort as kahn_topological_order
from tests.helpers import sample_text


class GeneratorTests(unittest.TestCase):
    def test_exact_edge_count_no_duplicates_no_self_loops(self):
        for directed in (True, False):
            data = random_graph(12, 20, directed=directed, seed=1)
            self.assertEqual(len(data.edges), 20)
            self.assertTrue(all(u != v for u, v in data.edges))
            keys = [(u, v) if directed else tuple(sorted((u, v))) for u, v in data.edges]
            self.assertEqual(len(keys), len(set(keys)))

    def test_same_seed_same_graph(self):
        self.assertEqual(random_graph(10, 15, seed=42).edges, random_graph(10, 15, seed=42).edges)

    def test_edge_count_is_capped_at_maximum(self):
        self.assertEqual(len(random_graph(5, 999, directed=False).edges), max_edges(5, False, False))
        self.assertEqual(len(random_graph(5, 999, directed=True).edges), 20)
        self.assertEqual(len(random_graph(5, 999, directed=True, dag=True).edges), 10)

    def test_dag_option_never_makes_a_cycle(self):
        for seed in range(20):
            data = random_graph(10, 25, directed=True, dag=True, seed=seed)
            self.assertIsNotNone(kahn_topological_order(build_graph(data)))

    def test_connected_means_everything_reachable_from_a(self):
        for directed in (True, False):
            for seed in range(10):
                data = random_graph(15, 18, directed=directed, connected=True, seed=seed)
                order = bfs(build_graph(data), "A", "reachable")[0]
                self.assertEqual(len(order), 15)

    def test_labels_switch_to_numbers_after_26(self):
        self.assertEqual(random_graph(26, 0).nodes[-1], "Z")
        self.assertEqual(random_graph(27, 0).nodes[-1], "27")

    def test_generated_text_round_trips_through_the_parser(self):
        result = api.make_random_graph(9, 12, directed=False, seed=3)
        self.assertTrue(result["ok"])
        parsed = parse_text(result["text"])
        self.assertEqual(len(parsed.nodes), 9)
        self.assertEqual(len(parsed.edges), 12)
        self.assertFalse(parsed.directed)

    def test_bad_input_is_an_error_not_a_crash(self):
        self.assertFalse(api.make_random_graph(0, 3)["ok"])
        self.assertFalse(api.make_random_graph(5, -1)["ok"])


class BenchmarkTests(unittest.TestCase):
    def test_matrix_checks_are_v_squared_list_checks_are_e(self):
        result = run_benchmark("dfs", [10, 40], edges_per_vertex=2)
        for row in result["rows"]:
            self.assertEqual(row["matrix_checks"], row["V"] ** 2)
            self.assertEqual(row["list_checks"], row["E"])

    def test_scc_counts_both_passes(self):
        row = run_benchmark("scc", [20])["rows"][0]
        self.assertEqual(row["matrix_checks"], 2 * 20 * 20)
        self.assertEqual(row["list_checks"], 2 * row["E"])

    def test_topo_benchmark_uses_dags(self):
        self.assertTrue(api.benchmark("topo", [10, 30])["ok"])

    def test_invalid_sizes_rejected(self):
        self.assertFalse(api.benchmark("dfs", [1])["ok"])
        self.assertFalse(api.benchmark("dfs", [5000])["ok"])
        self.assertFalse(api.benchmark("nope")["ok"])


class ShortestPathTests(unittest.TestCase):
    def test_paths_on_components_sample(self):
        paths = api.run_algorithm(sample_text("undirected_components.txt"), "bfs", "1")["summary"]["paths"]
        self.assertEqual(paths["1"], ["1"])
        self.assertEqual(paths["3"], ["1", "2", "3"])
        self.assertIsNone(paths["4"])  # other component: not reachable from 1
        self.assertIsNone(paths["6"])

    def test_path_length_equals_bfs_distance(self):
        for seed in range(10):
            text = api.make_random_graph(14, 22, directed=True, connected=True, seed=seed)["text"]
            summary = api.run_algorithm(text, "bfs", "A")["summary"]
            for v, path in summary["paths"].items():
                self.assertEqual(len(path) - 1, summary["dist"][v])
                self.assertEqual(path[0], "A")

    def test_every_path_step_is_a_real_edge(self):
        text = sample_text("demo_large.txt")
        data = parse_text(text)
        edges = set(data.edges)
        for v, path in api.run_algorithm(text, "bfs", "A")["summary"]["paths"].items():
            for a, b in zip(path or [], (path or [])[1:]):
                self.assertIn((a, b), edges)


if __name__ == "__main__":
    unittest.main()
