"""Event trace integrity: snapshots agree with events and with the summary."""

import unittest

from ui.api import run_algorithm
from ui.tracer import EVENT_KINDS
from ui.pseudocode import line_ids
from tests.helpers import SAMPLES, sample_text

ALGOS = ("bfs", "dfs", "topo", "scc")


def all_results():
    for name in SAMPLES:
        for algo in ALGOS:
            for scope in ("forest", "reachable"):
                r = run_algorithm(sample_text(name), algo, None, "list", scope)
                if r["ok"]:
                    yield name, algo, r


class TraceTests(unittest.TestCase):
    def test_pseudo_lines_and_kinds_exist(self):
        for name, algo, r in all_results():
            ids = line_ids(algo, r["directed"])
            for e in r["events"]:
                self.assertIn(e["pseudo_line"], ids, f"{name}/{algo}")
                self.assertIn(e["kind"], EVENT_KINDS)
                self.assertTrue(e["explain"])

    def test_colours_follow_discover_and_finish(self):
        for name, algo, r in all_results():
            expected = {v: "WHITE" for v in r["vertices"]}
            current_pass = 1
            for e in r["events"]:
                snap = e["snapshot"]
                if "color" not in snap:
                    continue  # intro events before the algorithm starts tracking
                pass_no = snap.get("view", {}).get("pass", 1)
                if pass_no != current_pass:  # Kosaraju pass 2 starts all WHITE again
                    current_pass = pass_no
                    expected = {v: "WHITE" for v in r["vertices"]}
                if e["kind"] == "discover":
                    expected[e["data"].get("v", e["data"]["u"])] = "GREY"
                elif e["kind"] == "finish":
                    expected[e["data"]["u"]] = "BLACK"
                self.assertEqual(snap["color"], expected, f"{name}/{algo}: {e['explain']}")

    def test_final_snapshot_matches_summary(self):
        for name, algo, r in all_results():
            if not r["events"]:
                continue
            final = r["events"][-1]["snapshot"]
            s = r["summary"]
            with self.subTest(sample=name, algo=algo):
                if algo in ("bfs", "dfs"):
                    self.assertEqual(final["order"], s["order"])
                    self.assertEqual(final["parent"], s["parent"])
                if algo == "bfs":
                    self.assertEqual(final["dist"], s["dist"])
                if algo in ("dfs", "topo"):
                    self.assertEqual(final["d"], s["d"])
                    self.assertEqual(final["f"], s["f"])
                if algo == "dfs":
                    tree = [[e["u"], e["v"]] for e in final["edge_classes"] if e["cls"] == "tree"]
                    self.assertEqual(tree, s["tree_edges"])
                if algo == "topo":
                    self.assertEqual(final["topo"], s["topo"] or [])
                    self.assertEqual(final["cycle"], s["cycle"] or [])
                if algo == "scc":
                    self.assertEqual(final["sccs"], s["sccs"])
                self.assertEqual(final["checks"], r["stats"]["edge_checks"])


if __name__ == "__main__":
    unittest.main()
