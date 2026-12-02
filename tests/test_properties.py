"""Representation equivalence, oracles and structural properties."""

import unittest
from collections import deque

from ui.api import run_algorithm
from algorithms.graph import make_graph as build_graph
from algorithms.graph import read_graph as parse_text
from algorithms.topo_scc import kahn_topological_sort as kahn_topological_order
from tests.helpers import SAMPLES, sample_text

ALGOS = ("bfs", "dfs", "topo", "scc")


def strip_checks(result: dict) -> dict:
    """Everything except the edge-check counts, which legitimately differ."""
    events = []
    for e in result["events"]:
        snap = {k: v for k, v in e["snapshot"].items() if k != "checks"}
        events.append((e["kind"], e["pseudo_line"], e["explain"], e["data"], snap))
    return {"summary": result["summary"], "events": events}


def reachable(graph, source):
    seen = {source}
    queue = deque([source])
    while queue:
        u = queue.popleft()
        for v in graph.neighbors(u):
            if v not in seen:
                seen.add(v)
                queue.append(v)
    return seen


class EquivalenceTests(unittest.TestCase):
    def test_list_and_matrix_agree_on_every_sample_and_algorithm(self):
        for name in SAMPLES:
            text = sample_text(name)
            start = build_graph(parse_text(text)).vertices()[0]
            for algo in ALGOS:
                with self.subTest(sample=name, algo=algo):
                    as_list = run_algorithm(text, algo, start, "list")
                    as_matrix = run_algorithm(text, algo, start, "matrix")
                    self.assertEqual(as_list["ok"], as_matrix["ok"])
                    if not as_list["ok"]:
                        self.assertEqual(as_list["error"], as_matrix["error"])
                        continue
                    self.assertEqual(strip_checks(as_list), strip_checks(as_matrix))
                    self.assertGreaterEqual(as_matrix["stats"]["edge_checks"],
                                            as_list["stats"]["edge_checks"])


class OracleTests(unittest.TestCase):
    def directed_samples(self):
        for name in SAMPLES:
            data = parse_text(sample_text(name))
            if data.directed:
                yield name, data

    def test_topological_orders_are_valid(self):
        data = parse_text(sample_text("dag.txt"))
        graph = build_graph(data)
        dfs_order = run_algorithm(sample_text("dag.txt"), "topo", "A")["summary"]["topo"]
        kahn_order = kahn_topological_order(graph)
        for order in (dfs_order, kahn_order):
            position = {v: i for i, v in enumerate(order)}
            self.assertEqual(sorted(order), sorted(graph.vertices()))
            for u, v in data.edges:
                self.assertLess(position[u], position[v], f"{u}->{v} in {order}")

    def test_kahn_agrees_on_cycles(self):
        for name, data in self.directed_samples():
            summary = run_algorithm(sample_text(name), "topo")["summary"]
            kahn = kahn_topological_order(build_graph(data))
            self.assertEqual(summary["is_dag"], kahn is not None, name)

    def test_scc_matches_brute_force(self):
        for name, data in self.directed_samples():
            graph = build_graph(data)
            reach = {v: reachable(graph, v) for v in graph.vertices()}
            sccs = run_algorithm(sample_text(name), "scc")["summary"]["sccs"]
            component_of = {v: i for i, comp in enumerate(sccs) for v in comp}
            for u in graph.vertices():
                for v in graph.vertices():
                    mutual = v in reach[u] and u in reach[v]
                    with self.subTest(sample=name, u=u, v=v):
                        self.assertEqual(mutual, component_of[u] == component_of[v])

    def test_tree_edges_equal_v_minus_trees(self):
        for name in SAMPLES:
            for algo in ("bfs", "dfs"):
                r = run_algorithm(sample_text(name), algo)
                s = r["summary"]
                self.assertEqual(len(s["tree_edges"]), r["stats"]["V"] - s["trees"], name)

    def test_every_back_edge_closes_a_cycle(self):
        for name in SAMPLES:
            s = run_algorithm(sample_text(name), "dfs")["summary"]
            for u, v in s["edge_classes"]["back"]:
                # v must be an ancestor of u (or u itself): walk up the parents from u.
                node = u
                while node is not None and node != v:
                    node = s["parent"][node]
                self.assertEqual(node, v, f"{name}: back edge {u}->{v}")

    def test_undirected_edges_classified_exactly_once(self):
        for name in SAMPLES:
            data = parse_text(sample_text(name))
            if data.directed:
                continue
            classes = run_algorithm(sample_text(name), "dfs")["summary"]["edge_classes"]
            self.assertEqual(classes["forward"], [])
            self.assertEqual(classes["cross"], [])
            seen = [frozenset(e) for cls in ("tree", "back") for e in classes[cls]]
            self.assertEqual(len(seen), len(set(seen)))
            self.assertEqual(set(seen), {frozenset(e) for e in data.edges})


if __name__ == "__main__":
    unittest.main()
