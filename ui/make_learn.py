"""Regenerate LEARN.md from docs/LEARN_template.md by running the real code.

    python -m ui.make_learn

Nothing in the generated tables is typed by hand: every number comes from
ui.api.run_algorithm, the same function the UI and CLI use.
"""

from __future__ import annotations

import os

from ui.api import run_algorithm

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SHORT = {"WHITE": "W", "GREY": "G", "BLACK": "B"}


def read(path: str) -> str:
    with open(os.path.join(ROOT, path), encoding="utf-8") as handle:
        return handle.read()


def cell(text: str) -> str:
    return str(text).replace("|", "\\|")


def colours(snapshot: dict, vertices: list[str]) -> str:
    colour = snapshot.get("color", {})
    return " ".join(f"{v}:{SHORT[colour.get(v, 'WHITE')]}" for v in vertices)


def dfs_trace() -> tuple[str, str]:
    result = run_algorithm(read("data/directed_edge_types.txt"), "dfs", "A", "list", "forest")
    vertices = result["vertices"]
    rows = ["| # | event | explanation | colours | call stack | d/f so far |",
            "|---|---|---|---|---|---|"]
    for i, event in enumerate(result["events"], start=1):
        snap = event["snapshot"]
        times = " ".join(
            f"{v}:{snap['d'][v]}/{snap['f'][v] if snap['f'][v] is not None else '–'}"
            for v in vertices if snap.get("d", {}).get(v) is not None)
        stack = " ".join(snap.get("stack", [])) or "–"
        rows.append(f"| {i} | {event['kind']} | {cell(event['explain'])} | "
                    f"{colours(snap, vertices)} | {stack} | {times or '–'} |")
    s = result["summary"]
    groups = "; ".join(f"{cls}: {', '.join(u + '→' + v for u, v in edges) or 'none'}"
                       for cls, edges in s["edge_classes"].items())
    times = ", ".join(f"{v} {s['d'][v]}/{s['f'][v]}" for v in vertices)
    return "\n".join(rows), f"d/f = {times}. Edge classes — {groups}."


def bfs_trace() -> tuple[str, str]:
    result = run_algorithm(read("data/undirected_components.txt"), "bfs", "1", "list", "forest")
    vertices = result["vertices"]
    rows = ["| # | event | explanation | colours | queue (front→back) | dist so far |",
            "|---|---|---|---|---|---|"]
    for i, event in enumerate(result["events"], start=1):
        snap = event["snapshot"]
        dist = " ".join(f"{v}:{snap['dist'][v]}" for v in vertices if snap["dist"][v] is not None)
        queue = " ".join(snap["queue"]) or "–"
        rows.append(f"| {i} | {event['kind']} | {cell(event['explain'])} | "
                    f"{colours(snap, vertices)} | {queue} | {dist or '–'} |")
    s = result["summary"]
    comps = s["components"]
    groups = ", ".join("{" + ", ".join(c) + "}" for c in comps["components"])
    text = (f"visit order {', '.join(s['order'])}; tree edges "
            f"{', '.join(u + '–' + v for u, v in s['tree_edges'])}; "
            f"{comps['count']} components: {groups}.")
    return "\n".join(rows), text


THEORY = {
    "bfs": ("O(V + E)", "O(V²)"),
    "dfs": ("O(V + E)", "O(V²)"),
    "topo": ("O(V + E)", "O(V²)"),
    "scc": ("O(V + E)", "O(V²)"),
}


def complexity() -> str:
    text = read("data/demo_large.txt")
    rows = ["| algorithm | time (list) | time (matrix) | space (list / matrix) | "
            "measured checks: list | measured checks: matrix |",
            "|---|---|---|---|---|---|"]
    sizes = None
    for algo, (list_time, matrix_time) in THEORY.items():
        as_list = run_algorithm(text, algo, "A", "list", "forest")
        as_matrix = run_algorithm(text, algo, "A", "matrix", "forest")
        sizes = as_list["stats"]
        rows.append(f"| {as_list['algo_name']} | {list_time} | {matrix_time} | O(V + E) / O(V²) | "
                    f"{as_list['stats']['edge_checks']} | {as_matrix['stats']['edge_checks']} |")
    v, e = sizes["V"], sizes["E"]
    rows.append("")
    rows.append(f"Measured on `demo_large.txt` (V = {v}, E = {e}, start A, forest scope). "
                f"For one traversal the list pays E = {e} checks (each adjacency list read once) "
                f"while the matrix pays V² = {v * v} (each row scanned once). SCC runs two DFS "
                f"passes, so both numbers double.")
    return "\n".join(rows)


def main() -> None:
    template = read("docs/LEARN_template.md")
    dfs_table, dfs_result = dfs_trace()
    bfs_table, bfs_result = bfs_trace()
    output = (template
              .replace("{{DFS_TRACE}}", dfs_table)
              .replace("{{DFS_RESULT}}", dfs_result)
              .replace("{{BFS_TRACE}}", bfs_table)
              .replace("{{BFS_RESULT}}", bfs_result)
              .replace("{{COMPLEXITY}}", complexity()))
    with open(os.path.join(ROOT, "LEARN.md"), "w", encoding="utf-8") as handle:
        handle.write(output)
    print("LEARN.md regenerated.")


if __name__ == "__main__":
    main()
