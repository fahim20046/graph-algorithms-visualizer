"""API purity tests and a real HTTP smoke test."""

import json
import threading
import unittest
import urllib.request

from ui import api
from ui.server import HOST, find_free_port, make_server
from tests.helpers import SAMPLES, sample_text


class ApiTests(unittest.TestCase):
    def test_run_is_json_serialisable_for_all_samples(self):
        for name in SAMPLES:
            for algo in ("bfs", "dfs", "topo", "scc"):
                for repr in ("list", "matrix"):
                    result = api.run_algorithm(sample_text(name), algo, None, repr)
                    json.dumps(result)  # raises if anything is not serialisable
                    if result["ok"]:
                        self.assertIn("structure", result)
                        self.assertTrue(result["pseudocode"])

    def test_samples_listed(self):
        names = [s["name"] for s in api.list_samples()]
        self.assertEqual(sorted(names), SAMPLES)
        self.assertEqual(len(names), 7)

    def test_parse_graph(self):
        ok = api.parse_graph("directed\nnode A 1 2\nA B\n")
        self.assertTrue(ok["ok"])
        self.assertEqual(ok["nodes"][0], {"id": "A", "x": 1.0, "y": 2.0})
        bad = api.parse_graph("directed\nA\n")
        self.assertFalse(bad["ok"])
        self.assertEqual(bad["parse_error"]["line"], 2)


class ServerSmokeTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.port = find_free_port(8765)
        cls.server = make_server(cls.port)
        cls.thread = threading.Thread(target=cls.server.serve_forever, daemon=True)
        cls.thread.start()
        cls.base = f"http://{HOST}:{cls.port}"

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()
        cls.server.server_close()

    def get(self, path):
        with urllib.request.urlopen(self.base + path, timeout=5) as response:
            return response.status, response.read()

    def post(self, path, payload):
        request = urllib.request.Request(
            self.base + path, data=json.dumps(payload).encode(), method="POST",
            headers={"Content-Type": "application/json"})
        with urllib.request.urlopen(request, timeout=5) as response:
            return json.loads(response.read())

    def test_binds_to_localhost_only(self):
        self.assertEqual(self.server.server_address[0], "127.0.0.1")

    def test_index_samples_and_run(self):
        status, body = self.get("/")
        self.assertEqual(status, 200)
        self.assertIn(b"Graph Explorer", body)
        status, body = self.get("/api/samples")
        self.assertEqual(len(json.loads(body)["samples"]), 7)
        result = self.post("/api/run", {"text": sample_text("dag.txt"), "algo": "topo",
                                        "start": "A", "repr": "list", "scope": "forest"})
        self.assertTrue(result["ok"])
        self.assertEqual(result["summary"]["topo"], ["B", "D", "A", "C", "E"])
        parsed = self.post("/api/parse", {"text": "undirected\nA B\n"})
        self.assertTrue(parsed["ok"])


if __name__ == "__main__":
    unittest.main()


class HostingModeTests(unittest.TestCase):
    """python run.py stays private; hosting mode (PORT set) is public but size-limited."""

    def test_local_mode_binds_only_this_computer(self):
        server = make_server(find_free_port(8765))
        try:
            self.assertEqual(server.server_address[0], "127.0.0.1")
        finally:
            server.server_close()

    def test_public_mode_refuses_huge_graphs(self):
        server = make_server(find_free_port(8765), public=True)
        port = server.server_address[1]
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        try:
            self.assertEqual(server.server_address[0], "0.0.0.0")
            big = "directed\n" + "".join(f"{i} {i + 1}\n" for i in range(400))
            small = sample_text("dag.txt")
            for text, ok in ((big, False), (small, True)):
                request = urllib.request.Request(
                    f"http://127.0.0.1:{port}/api/run", method="POST",
                    data=json.dumps({"text": text, "algo": "bfs"}).encode("utf-8"),
                    headers={"Content-Type": "application/json"})
                with urllib.request.urlopen(request, timeout=10) as response:
                    body = json.loads(response.read())
                self.assertEqual(body["ok"], ok, body.get("error"))
        finally:
            server.shutdown()
            server.server_close()
