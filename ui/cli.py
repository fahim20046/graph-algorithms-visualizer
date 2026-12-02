"""Command-line runner (the text fallback for the demo).

    python -m ui.cli data/dag.txt --algo dfs --start A --repr list --scope forest --trace
"""

from __future__ import annotations

import argparse
import sys

from .api import ALGORITHMS, run_algorithm


def _fmt(value) -> str:
    return "-" if value is None else str(value)


def print_table(headers: list[str], rows: list[list]) -> None:
    """Print rows as an aligned plain-text table."""
    cells = [[_fmt(c) for c in row] for row in rows]
    widths = [len(h) for h in headers]
    for row in cells:
        for i, cell in enumerate(row):
            widths[i] = max(widths[i], len(cell))
    print("  ".join(h.ljust(w) for h, w in zip(headers, widths)))
    print("  ".join("-" * w for w in widths))
    for row in cells:
        print("  ".join(c.ljust(w) for c, w in zip(row, widths)))
    print()


def _edges_text(edges: list[list[str]], arrow: str) -> str:
    return ", ".join(f"{u}{arrow}{v}" for u, v in edges) or "(none)"


def print_vertex_table(result: dict) -> None:
    s = result["summary"]
    vertices = result["vertices"]
    if result["algo"] == "bfs":
        rows = [[v, s["dist"][v], s["parent"][v]] for v in vertices]
        print_table(["vertex", "dist", "parent"], rows)
    elif result["algo"] in ("dfs", "topo"):
        rows = [[v, s["d"][v], s["f"][v], s["parent"][v]] for v in vertices]
        print_table(["vertex", "d", "f", "parent"], rows)
    else:
        rows = [[v, s["pass1_d"][v], s["pass1_f"][v]] for v in vertices]
        print_table(["vertex", "pass-1 d", "pass-1 f"], rows)


def print_components(comp: dict) -> None:
    if comp["kind"] == "undirected":
        groups = "  ".join("{" + ", ".join(c) + "}" for c in comp["components"])
        print(f"Connected components: {comp['count']}   {groups}")
    else:
        weak = "  ".join("{" + ", ".join(c) + "}" for c in comp["weak_components"])
        strong = "  ".join("{" + ", ".join(c) + "}" for c in comp["sccs"])
        print(f"Weakly connected components:   {comp['weak_count']}   {weak}")
        print(f"Strongly connected components: {comp['scc_count']}   {strong}")
    print(f"Note: {comp['note']}")


def print_result(result: dict) -> None:
    s = result["summary"]
    arrow = "→" if result["directed"] else "–"
    kind = "directed" if result["directed"] else "undirected"
    print(f"{result['algo_name']} on a {kind} graph  |  start = {result['start']}  |  "
          f"representation = {result['repr']}  |  scope = {result['scope']}")
    print(f"V = {result['stats']['V']}, E = {result['stats']['E']}, "
          f"edge checks = {result['stats']['edge_checks']}, events = {result['stats']['events']}")
    for warning in result["warnings"]:
        print(f"warning: {warning}")
    print()

    if "order" in s:
        print(f"Visit order: {', '.join(s['order'])}")
    print_vertex_table(result)
    classes = s.get("pass1_edge_classes") or s.get("edge_classes") or {}
    if classes:
        label = "Edge classes (pass 1)" if result["algo"] == "scc" else "Edge classes"
        print(label + ":")
        print_table(["class", "count", "edges"],
                    [[cls, len(es), _edges_text(es, arrow)] for cls, es in classes.items()])
    if result["algo"] == "topo":
        if s["is_dag"]:
            print(f"Topological order: {', '.join(s['topo'])}")
        else:
            print(f"Not a DAG: topological sort rejected. Cycle: {'→'.join(s['cycle'])}")
    if result["algo"] == "scc":
        groups = "  ".join("{" + ", ".join(c) + "}" for c in s["sccs"])
        print(f"SCCs ({s['scc_count']}): {groups}")
    if "trees" in s:
        print(f"Trees in this traversal: {s['trees']}")
    print_components(s["components"])
    if "note" in s:
        print(f"Note: {s['note']}")


def main(argv: list[str] | None = None) -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")  # Windows consoles default to cp1252
    parser = argparse.ArgumentParser(description="Run a graph algorithm on an edge-list file.")
    parser.add_argument("file")
    parser.add_argument("--algo", choices=list(ALGORITHMS), default="dfs")
    parser.add_argument("--start", default=None)
    parser.add_argument("--repr", choices=["list", "matrix"], default="list")
    parser.add_argument("--scope", choices=["reachable", "forest"], default="forest")
    parser.add_argument("--trace", action="store_true", help="print every event's explanation")
    args = parser.parse_args(argv)

    with open(args.file, encoding="utf-8") as handle:
        text = handle.read()
    result = run_algorithm(text, args.algo, args.start, args.repr, args.scope)
    if not result["ok"]:
        print(f"error: {result['error']}")
        return 1

    if args.trace:
        for i, event in enumerate(result["events"], start=1):
            print(f"{i:>4}. [{event['kind']:<13}] {event['explain']}")
        print()
    print_result(result)
    return 0


if __name__ == "__main__":
    sys.exit(main())
