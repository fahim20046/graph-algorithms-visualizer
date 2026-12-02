"""Exact, hand-verified values from PROMPT section 7, plus edge cases."""

import unittest

from ui.api import run_algorithm
from tests.helpers import sample_text


def run(name, algo, start=None, repr="list", scope="forest"):
    result = run_algorithm(sample_text(name), algo, start, repr, scope)
    assert result["ok"], result.get("error")
    return result["summary"]


class ExpectedValueTests(unittest.TestCase):
    def test_undirected_components(self):
        comp = run("undirected_components.txt", "dfs", "1")["components"]
        self.assertEqual(comp["count"], 3)
        self.assertEqual(comp["components"], [["1", "2", "3"], ["4", "5"], ["6"]])
        self.assertEqual(run("undirected_components.txt", "bfs", "1")["trees"], 3)

    def test_directed_edge_types(self):
        for repr in ("list", "matrix"):
            s = run("directed_edge_types.txt", "dfs", "A", repr)
            self.assertEqual(s["d"], {"A": 1, "B": 2, "C": 3, "D": 7})
            self.assertEqual(s["f"], {"A": 6, "B": 5, "C": 4, "D": 8})
            self.assertEqual(s["edge_classes"]["tree"], [["A", "B"], ["B", "C"]])
            self.assertEqual(s["edge_classes"]["back"], [["C", "A"]])
            self.assertEqual(s["edge_classes"]["forward"], [["A", "C"]])
            self.assertEqual(s["edge_classes"]["cross"], [["D", "B"]])

    def test_directed_edge_types_scc_and_topo(self):
        scc = run("directed_edge_types.txt", "scc", "A")
        self.assertEqual(sorted(map(tuple, scc["sccs"])), [("A", "B", "C"), ("D",)])
        topo = run("directed_edge_types.txt", "topo", "A")
        self.assertFalse(topo["is_dag"])
        self.assertIsNone(topo["topo"])
        self.assertEqual(topo["cycle"], ["A", "B", "C", "A"])

    def test_dag(self):
        s = run("dag.txt", "topo", "A")
        self.assertEqual(s["d"], {"A": 1, "C": 2, "E": 3, "B": 7, "D": 8})
        self.assertEqual(s["f"], {"A": 6, "C": 5, "E": 4, "B": 10, "D": 9})
        self.assertEqual(s["topo"], ["B", "D", "A", "C", "E"])
        dfs = run("dag.txt", "dfs", "A")
        self.assertEqual(dfs["d"], s["d"])
        self.assertEqual(dfs["f"], s["f"])

    def test_undirected_cycle_has_back_edge_and_two_components(self):
        s = run("undirected_cycle.txt", "dfs", "A")
        self.assertGreaterEqual(len(s["edge_classes"]["back"]), 1)
        self.assertEqual(s["components"]["count"], 2)

    def test_directed_sccs_has_three(self):
        s = run("directed_sccs.txt", "scc", "A")
        self.assertEqual(s["scc_count"], 3)
        self.assertEqual(sorted(map(tuple, s["sccs"])),
                         [("A", "B", "C"), ("D", "E", "F", "G"), ("H", "I")])

    def test_demo_large_size(self):
        r = run_algorithm(sample_text("demo_large.txt"), "dfs", "A")
        self.assertTrue(12 <= r["stats"]["V"] <= 15)
        self.assertTrue(r["directed"])

    def test_bfs_distances(self):
        s = run("undirected_components.txt", "bfs", "1")
        self.assertEqual(s["order"], ["1", "2", "3", "4", "5", "6"])
        self.assertEqual(s["dist"], {"1": 0, "2": 1, "3": 2, "4": 0, "5": 1, "6": 0})
        self.assertEqual(s["tree_edges"], [["1", "2"], ["2", "3"], ["4", "5"]])

    def test_reachable_scope(self):
        s = run("undirected_components.txt", "bfs", "4", scope="reachable")
        self.assertEqual(s["order"], ["4", "5"])
        self.assertEqual(s["components"]["count"], 3)  # components always use forest


class EdgeCaseTests(unittest.TestCase):
    def test_empty_graph(self):
        for algo in ("bfs", "dfs", "topo", "scc"):
            r = run_algorithm("directed\n", algo)
            self.assertTrue(r["ok"], algo)
            self.assertEqual(r["stats"]["V"], 0)

    def test_single_node(self):
        r = run_algorithm("undirected\nnode X\n", "dfs", "X")
        self.assertEqual(r["summary"]["d"], {"X": 1})
        self.assertEqual(r["summary"]["f"], {"X": 2})

    def test_self_loop(self):
        r = run_algorithm("directed\nA A\n", "dfs", "A")
        self.assertEqual(r["summary"]["edge_classes"]["back"], [["A", "A"]])
        topo = run_algorithm("directed\nA A\n", "topo", "A")["summary"]
        self.assertFalse(topo["is_dag"])
        self.assertEqual("→".join(topo["cycle"]), "A→A")

    def test_disconnected_directed(self):
        r = run_algorithm("directed\nA B\nC D\nnode E\n", "dfs", "A")["summary"]
        self.assertEqual(r["trees"], 3)
        self.assertEqual(r["components"]["weak_count"], 3)
        self.assertEqual(r["components"]["scc_count"], 5)

    def test_nonexistent_start(self):
        r = run_algorithm("directed\nA B\n", "bfs", "Z")
        self.assertFalse(r["ok"])
        self.assertIn("Z", r["error"])

    def test_undirected_topo_and_scc_give_message(self):
        for algo in ("topo", "scc"):
            r = run_algorithm("undirected\nA B\n", algo, "A")
            self.assertFalse(r["ok"])
            self.assertIn("directed", r["error"])

    def test_bad_algorithm_and_parse_error(self):
        self.assertFalse(run_algorithm("directed\n", "dijkstra")["ok"])
        r = run_algorithm("sideways\n", "bfs")
        self.assertFalse(r["ok"])
        self.assertEqual(r["parse_error"]["line"], 1)


if __name__ == "__main__":
    unittest.main()
