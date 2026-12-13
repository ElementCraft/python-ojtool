import io
import tempfile
import unittest
from pathlib import Path

from ojtool import Writer


class WriterTest(unittest.TestCase):
    def make_writer(self, **kwargs):
        stream = io.StringIO()
        return stream, Writer(stream, **kwargs)

    def test_write_and_writeln(self):
        stream, w = self.make_writer()
        w.write("A")
        w.writeln("B")
        w.writeln(1, 2, 3)
        w.close()
        self.assertEqual(stream.getvalue(), "A B\n1 2 3\n")

    def test_flatten_nested_lists(self):
        stream, w = self.make_writer()
        w.writeln([1, [2, 3], (4, 5)])
        w.close()
        self.assertEqual(stream.getvalue(), "1 2 3 4 5\n")

    def test_lines_and_matrix(self):
        stream, w = self.make_writer()
        w.lines([[1, 2], [3, 4]])
        w.matrix([[5, 6]])
        w.close()
        self.assertEqual(stream.getvalue(), "1 2\n3 4\n5 6\n")

    def test_empty_line_and_raw(self):
        stream, w = self.make_writer()
        w.writeln()
        w.raw("raw")
        w.write("text")
        w.writeln()
        w.close()
        self.assertEqual(stream.getvalue(), "\nraw text\n")

    def test_sep(self):
        stream, w = self.make_writer()
        w.writeln([1, 2, 3], sep=",")
        w.close()
        self.assertEqual(stream.getvalue(), "1,2,3\n")

    def test_no_final_newline(self):
        stream, w = self.make_writer(ensure_final_newline=False)
        w.write("x")
        w.close()
        self.assertEqual(stream.getvalue(), "x")

    def test_file_path_and_lf(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "1.in"
            with Writer(path) as w:
                w.writeln([1, 2, 3])
            raw = path.read_bytes()
            self.assertNotIn(b"\r\n", raw)
            self.assertEqual(raw, b"1 2 3\n")

    def test_closed_writer(self):
        stream, w = self.make_writer()
        w.close()
        with self.assertRaises(ValueError):
            w.write("x")


if __name__ == "__main__":
    unittest.main()
