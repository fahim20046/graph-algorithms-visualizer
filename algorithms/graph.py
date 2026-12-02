# Reading a graph from an edge-list file and storing it two ways:
# as an adjacency list and as an adjacency matrix.
#
# File format:
#     # comments start with #
#     directed            <- first line: "directed" or "undirected"
#     node A 120 80       <- optional: a node (lets us have isolated nodes), optional x y
#     A B                 <- an edge from A to B (a 3rd column, a weight, is ignored)
#
# Cost of the operations (V vertices, E edges, deg(u) = number of neighbours of u):
#
#                     adjacency list          adjacency matrix
#   build             O(V log V + E log E)    O(V log V + V^2)
#   neighbors(u)      O(deg(u))               O(V)   (must scan the whole row)
#   has_edge(u, v)    O(deg(u))               O(1)
#   memory            O(V + E)                O(V^2)

from algorithms.data_structures import HashMap, HashSet, merge_sort, comes_before

LABEL_CHARACTERS = "abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789_-"


class ParseError(Exception):
    # An error in the input file. It remembers the line number and gives a hint.
    def __init__(self, line_no, text, message, hint):
        self.line_no = line_no
        self.text = text
        self.message = message
        self.hint = hint
        super().__init__(f"line {line_no}: {message} -> '{text}'. Hint: {hint}")


class GraphData:
    # What we read from the file, before choosing list or matrix.
    def __init__(self, directed):
        self.directed = directed
        self.nodes = []          # in the order we first saw them
        self.edges = []          # list of (u, v)
        self.positions = HashMap()   # node -> (x, y) if the file gave coordinates
        self.warnings = []


def valid_label(label):
    if label == "node" or label == "":
        return False
    for ch in label:
        if ch not in LABEL_CHARACTERS:
            return False
    return True


def check_label(label, line_no, raw):
    if not valid_label(label):
        raise ParseError(line_no, raw, f"invalid node label '{label}'",
                         "labels may only use letters, digits, '_' and '-' (and cannot be 'node')")


def read_graph(text):
    # Read the edge-list text line by line. Raises ParseError with the line number.
    data = None
    seen_nodes = HashSet()
    seen_edges = HashSet()

    def add_node(label):
        if label not in seen_nodes:
            seen_nodes.add(label)
            data.nodes.append(label)

    line_no = 0
    for raw_line in text.splitlines():
        line_no += 1
        raw = raw_line.strip()
        content = raw_line.split("#")[0].strip()     # remove comments
        if content == "":
            continue
        parts = content.split()

        # 1) the first real line says the graph type
        if data is None:
            if len(parts) == 1 and parts[0].lower() == "directed":
                data = GraphData(True)
            elif len(parts) == 1 and parts[0].lower() == "undirected":
                data = GraphData(False)
            else:
                raise ParseError(line_no, raw, "the first non-comment line must say the graph type",
                                 "write 'directed' or 'undirected' on its own line")
            continue

        # 2) a node line:  node A   or   node A x y
        if parts[0].lower() == "node":
            if len(parts) != 2 and len(parts) != 4:
                raise ParseError(line_no, raw, "a node line needs a label and optionally both x and y",
                                 "use 'node A' or 'node A 120 80'")
            label = parts[1]
            check_label(label, line_no, raw)
            if label in seen_nodes and len(parts) == 2:
                data.warnings.append(f"line {line_no}: node {label} declared twice; kept one")
            add_node(label)
            if len(parts) == 4:
                try:
                    data.positions[label] = (float(parts[2]), float(parts[3]))
                except ValueError:
                    raise ParseError(line_no, raw, "node coordinates must be numbers",
                                     "example: 'node A 120 80'") from None
            continue

        # 3) an edge line:  A B   or   A B weight
        if len(parts) < 2 or len(parts) > 3:
            raise ParseError(line_no, raw, "an edge line needs exactly two node labels",
                             "write 'A B' (an optional third column is a weight and is ignored)")
        u = parts[0]
        v = parts[1]
        check_label(u, line_no, raw)
        check_label(v, line_no, raw)
        if len(parts) == 3:
            data.warnings.append(f"line {line_no}: weight '{parts[2]}' ignored (graph is unweighted)")

        # In an undirected graph A-B and B-A are the same edge.
        key = (u, v)
        if not data.directed and comes_before(v, u):
            key = (v, u)
        if key in seen_edges:
            data.warnings.append(f"line {line_no}: duplicate edge {u} {v} ignored")
            continue
        seen_edges.add(key)
        add_node(u)
        add_node(v)
        data.edges.append((u, v))

    if data is None:
        raise ParseError(1, "", "the file is empty", "start the file with 'directed' or 'undirected'")
    return data


def read_graph_file(path):
    with open(path, encoding="utf-8") as f:
        return read_graph(f.read())


def stored_pairs(directed, edges):
    # Pairs we really store. An undirected edge u-v is stored as u->v and v->u.
    pairs = []
    for (u, v) in edges:
        pairs.append((u, v))
        if not directed and u != v:
            pairs.append((v, u))
    return pairs


class AdjacencyList:
    # For every vertex we keep a list of its neighbours (sorted in natural order).

    def __init__(self, directed, vertices, edges):
        self.directed = directed
        self.vertex_list = merge_sort(vertices)
        self.edge_list = list(edges)
        self.edge_checks = 0                 # counts how much work neighbors() did
        self.adj = HashMap()
        for v in self.vertex_list:
            self.adj[v] = []
        already = HashSet()
        for (u, v) in stored_pairs(directed, edges):
            if (u, v) not in already:
                already.add((u, v))
                self.adj[u].append(v)
        for v in self.vertex_list:
            self.adj[v] = merge_sort(self.adj[v])

    def vertices(self):
        return list(self.vertex_list)

    def neighbors(self, u):
        # We only look at the neighbours that really exist: deg(u) checks.
        self.edge_checks += len(self.adj[u])
        return list(self.adj[u])

    def has_edge(self, u, v):
        self.edge_checks += 1
        return u in self.adj and v in self.adj[u]

    def reversed(self):
        # G^T: the same graph with every edge turned around (needed for SCC).
        flipped = []
        for (u, v) in self.edge_list:
            flipped.append((v, u))
        return AdjacencyList(self.directed, self.vertex_list, flipped)

    def as_undirected(self):
        return AdjacencyList(False, self.vertex_list, without_duplicates(self.edge_list))


class AdjacencyMatrix:
    # A V x V table: matrix[i][j] = 1 if there is an edge from vertex i to vertex j.

    def __init__(self, directed, vertices, edges):
        self.directed = directed
        self.vertex_list = merge_sort(vertices)
        self.edge_list = list(edges)
        self.edge_checks = 0
        self.index = HashMap()               # label -> row/column number
        for i in range(len(self.vertex_list)):
            self.index[self.vertex_list[i]] = i
        n = len(self.vertex_list)
        self.matrix = []
        for i in range(n):
            self.matrix.append([0] * n)
        for (u, v) in stored_pairs(directed, edges):
            self.matrix[self.index[u]][self.index[v]] = 1

    def vertices(self):
        return list(self.vertex_list)

    def neighbors(self, u):
        # A matrix has no list of neighbours, so we scan the whole row: V checks.
        row = self.matrix[self.index[u]]
        result = []
        for j in range(len(row)):
            self.edge_checks += 1
            if row[j] == 1:
                result.append(self.vertex_list[j])   # columns are already in natural order
        return result

    def has_edge(self, u, v):
        self.edge_checks += 1
        return self.matrix[self.index[u]][self.index[v]] == 1

    def reversed(self):
        flipped = []
        for (u, v) in self.edge_list:
            flipped.append((v, u))
        return AdjacencyMatrix(self.directed, self.vertex_list, flipped)


    def as_undirected(self):
        return AdjacencyMatrix(False, self.vertex_list, without_duplicates(self.edge_list))


def without_duplicates(edges):
    # A->B and B->A become one undirected edge (used for weakly connected components).
    seen = HashSet()
    kept = []
    for (u, v) in edges:
        key = (u, v)
        if comes_before(v, u):
            key = (v, u)
        if key not in seen:
            seen.add(key)
            kept.append((u, v))
    return kept


def make_graph(data, kind="list"):
    if kind == "list":
        return AdjacencyList(data.directed, data.nodes, data.edges)
    if kind == "matrix":
        return AdjacencyMatrix(data.directed, data.nodes, data.edges)
    raise ValueError(f"unknown representation '{kind}' (use 'list' or 'matrix')")


def root_order(vertices, start, scope):
    # In which order do we try to start new trees?
    #   "reachable": only from the start vertex
    #   "forest":    the start first, then every other vertex, so every vertex gets visited
    if start is None:
        if scope == "forest":
            return list(vertices)
        return []
    if scope == "reachable":
        return [start]
    if scope == "forest":
        result = [start]
        for v in vertices:
            if v != start:
                result.append(v)
        return result
    raise ValueError(f"unknown scope '{scope}' (use 'reachable' or 'forest')")
