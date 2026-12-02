import unittest

from algorithms.data_structures import merge_sort as natural_sorted
from algorithms.graph import ParseError, read_graph as parse_text
from ui.api import error_dict


class ParserTests(unittest.TestCase):
    def test_valid_file_with_comments_and_positions(self):
        data = parse_text("# hi\n\ndirected  # type\nnode A 10 20\nA B  # edge\nB C\n")
        self.assertTrue(data.directed)
        self.assertEqual(data.nodes, ["A", "B", "C"])
        self.assertEqual(data.edges, [("A", "B"), ("B", "C")])
        self.assertEqual(data.positions["A"], (10.0, 20.0))
        self.assertEqual(data.warnings, [])

    def test_isolated_nodes(self):
        data = parse_text("undirected\nnode X\nnode Y\nX Z\n")
        self.assertEqual(data.nodes, ["X", "Y", "Z"])
        self.assertEqual(data.edges, [("X", "Z")])

    def test_duplicate_edges_warn_and_keep_one(self):
        data = parse_text("directed\nA B\nA B\nB A\n")
        self.assertEqual(data.edges, [("A", "B"), ("B", "A")])  # B->A is a different edge
        self.assertEqual(len(data.warnings), 1)
        undirected = parse_text("undirected\nA B\nB A\n")
        self.assertEqual(undirected.edges, [("A", "B")])  # same undirected edge
        self.assertIn("line 3", undirected.warnings[0])

    def test_self_loop_allowed_and_stored_once(self):
        data = parse_text("directed\nA A\nA A\n")
        self.assertEqual(data.edges, [("A", "A")])

    def test_weight_column_ignored_with_warning(self):
        data = parse_text("directed\nA B 7\n")
        self.assertEqual(data.edges, [("A", "B")])
        self.assertIn("weight", data.warnings[0])

    def test_natural_sort(self):
        self.assertEqual(natural_sorted(["10", "B", "2", "A", "1"]), ["1", "2", "10", "A", "B"])

    def assertParseError(self, text, line):
        with self.assertRaises(ParseError) as ctx:
            parse_text(text)
        self.assertEqual(ctx.exception.line_no, line)
        self.assertTrue(ctx.exception.hint)
        return ctx.exception

    def test_errors_report_line_numbers(self):
        self.assertParseError("", 1)                                 # empty file
        self.assertParseError("# only a comment\n", 1)                # still empty
        self.assertParseError("# c\nsideways\nA B\n", 2)              # bad header
        self.assertParseError("directed graph\n", 1)                  # header with extra words
        self.assertParseError("directed\nA B\nA\n", 3)                # edge with one endpoint
        self.assertParseError("directed\nA B C D\n", 2)               # too many columns
        self.assertParseError("directed\nnode\n", 2)                  # node without label
        self.assertParseError("directed\nnode A 5\n", 2)              # only one coordinate
        self.assertParseError("directed\n\nnode A x y\n", 3)          # non-numeric coordinates
        err = self.assertParseError("directed\nA B\nA b@d\n", 3)      # bad label
        self.assertEqual(err.text, "A b@d")

    def test_error_dict_is_complete(self):
        try:
            parse_text("directed\nA\n")
        except ParseError as err:
            self.assertEqual(set(error_dict(err)), {"line", "text", "message", "hint"})


if __name__ == "__main__":
    unittest.main()
