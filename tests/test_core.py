import json
import shutil
import tempfile
import unittest
import zipfile
from pathlib import Path

from ojtool import BuildError, IO, TestData, rand


def write_std(directory: Path, code: str) -> Path:
    path = directory / "std.py"
    path.write_text(code, encoding="utf-8")
    return path


SUM_STD = """
import sys
n = int(sys.stdin.readline())
a = list(map(int, sys.stdin.read().split()))
print(sum(a))
"""

SUM_ALL_STD = """
import sys
print(sum(map(int, sys.stdin.read().split())))
"""


class FlatTest(unittest.TestCase):
    def test_flat_generation(self):
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            std = write_std(base, SUM_STD)
            t = TestData(base / "data", std=std, seed=123, verbose=False)

            @t.case(1)
            def _(w):
                w.line(3)
                w.line([1, 2, 3])

            @t.case(2)
            def _(w, case):
                self.assertEqual(case.id, 2)
                self.assertIsNotNone(case.runtime_seed)
                w.line(2)
                w.line([4, 5])

            results = t.run()
            data = base / "data"
            self.assertEqual((data / "1.in").read_text(encoding="utf-8"), "3\n1 2 3\n")
            self.assertEqual((data / "1.out").read_text(encoding="utf-8"), "6\n")
            self.assertEqual((data / "2.in").read_text(encoding="utf-8"), "2\n4 5\n")
            self.assertEqual((data / "2.out").read_text(encoding="utf-8"), "9\n")
            self.assertFalse((data / "config.yaml").exists())
            self.assertFalse((data / "subtasks.json").exists())
            self.assertEqual(len(results), 2)
            self.assertEqual(t.seed, 123)

    def test_reproducible_seed(self):
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            std = write_std(base, SUM_STD)

            def build(out_name, seed):
                t = TestData(base / out_name, std=std, seed=seed, verbose=False)

                @t.case(1)
                def _(w):
                    n = rand.int(5, 10)
                    w.line(n)
                    w.line(rand.ints(n, 1, 1000))

                t.run()
                return (base / out_name / "1.in").read_text(encoding="utf-8")

            first = build("a", 7)
            second = build("b", 7)
            third = build("c", 8)
            self.assertEqual(first, second)
            self.assertNotEqual(first, third)

    def test_only_and_clean(self):
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            std = write_std(base, SUM_STD)
            t = TestData(base / "data", std=std, seed=1, verbose=False)

            def make_case(case_id):
                def generate(w):
                    w.line(case_id)

                return generate

            for case_id in (1, 2, 3):
                t.add_case(case_id, make_case(case_id))

            results = t.run(only=2)
            self.assertEqual(len(results), 1)
            self.assertTrue((base / "data" / "2.in").exists())
            self.assertFalse((base / "data" / "1.in").exists())

            t.run()
            self.assertTrue((base / "data" / "1.in").exists())
            removed = t.clean()
            self.assertGreaterEqual(removed, 6)
            self.assertFalse((base / "data" / "1.in").exists())

    def test_no_std(self):
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            t = TestData(base / "data", verbose=False)

            @t.case(1)
            def _(w):
                w.line(1, 2, 3)

            result = t.run()[0]
            self.assertEqual((base / "data" / "1.in").read_text(), "1 2 3\n")
            self.assertFalse((base / "data" / "1.out").exists())
            self.assertIsNone(result.output_path)

    def test_custom_filename_and_duplicate(self):
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            t = TestData(base / "data", verbose=False)

            @t.case(1, filename="sample")
            def _(w):
                w.line(1)

            t.run()
            self.assertTrue((base / "data" / "sample.in").exists())

            t2 = TestData(base / "data2", verbose=False)
            t2.add_case(1, lambda w: w.line(1), filename="same")
            t2.add_case(2, lambda w: w.line(2), filename="same")
            with self.assertRaises(ValueError):
                t2.run()

    def test_std_failure_keeps_input(self):
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            std = write_std(base, "import sys\nsys.exit(2)\n")
            t = TestData(base / "data", std=std, seed=1, verbose=False)

            @t.case(1)
            def _(w):
                w.line(1)

            with self.assertRaises(BuildError):
                t.run()
            self.assertTrue((base / "data" / "1.in").exists())
            self.assertFalse((base / "data" / "1.out").exists())

    def test_non_strict_failure(self):
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            std = write_std(base, "import sys\nsys.exit(2)\n")
            t = TestData(base / "data", std=std, seed=1, verbose=False, strict=False)

            @t.case(1)
            def _(w):
                w.line(1)

            result = t.run()[0]
            self.assertIsNotNone(result.error)
            self.assertTrue((base / "data" / "1.in").exists())

    def test_timeout(self):
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            std = write_std(base, "import time\ntime.sleep(2)\n")
            t = TestData(base / "data", std=std, seed=1, verbose=False, timeout=0.2)

            @t.case(1)
            def _(w):
                w.line(1)

            with self.assertRaises(BuildError):
                t.run()

    def test_case_without_parentheses(self):
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            t = TestData(base / "data", verbose=False)

            @t.case
            def _(w):
                w.line(1)

            @t.case
            def _(w):
                w.line(2)

            t.run()
            self.assertTrue((base / "data" / "1.in").exists())
            self.assertTrue((base / "data" / "2.in").exists())


class FlatSubtaskTest(unittest.TestCase):
    def test_subtasks_json(self):
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            std = write_std(base, SUM_STD)
            t = TestData(base / "data", std=std, seed=4, verbose=False)
            t.subtask(1, score=40, name="小数据")
            t.subtask(2, score=60, depends=[1])
            t.add_case(1, lambda w: w.line(1), subtask=1)
            t.add_case(2, lambda w: w.line(2), subtask=2)
            t.add_case(3, lambda w: w.line(3))

            t.run()
            payload = json.loads((base / "data" / "subtasks.json").read_text(encoding="utf-8"))
            self.assertEqual(payload["seed"], 4)
            self.assertEqual(len(payload["subtasks"]), 2)
            self.assertEqual(payload["subtasks"][0]["name"], "小数据")
            self.assertEqual(payload["subtasks"][0]["cases"][0]["input"], "1.in")
            self.assertEqual(payload["subtasks"][1]["depends"], [1])
            self.assertEqual(payload["ungrouped"][0]["id"], 3)
            self.assertEqual(payload["ungrouped"][0]["input"], "3.in")


class HydroTest(unittest.TestCase):
    def test_subtasks_config(self):
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            std = write_std(base, SUM_STD)
            t = TestData(
                base / "testdata",
                std=std,
                seed=3,
                verbose=False,
                format="hydro",
                prefix="x_",  # 子任务模式应忽略 prefix，仍使用 data<id>-<n>
                time_limit=1,
                memory_limit=256,
            )
            t.subtask(1, score=30, name="small")
            t.subtask(2, score=70, depends=[1])

            @t.case(1, subtask=1)
            def _(w):
                w.line(2)
                w.line([1, 2])

            @t.case(2, subtask=1)
            def _(w):
                w.line(3)
                w.line([3, 4, 5])

            @t.case(3, subtask=2)
            def _(w):
                w.line(4)
                w.line([1, 2, 3, 4])

            results = t.run(zip=True)
            data = base / "testdata"
            self.assertEqual(len(results), 3)
            for name in ("data1-1.in", "data1-2.in", "data2-1.in"):
                self.assertTrue((data / name).exists(), name)
                self.assertTrue((data / name.replace(".in", ".out")).exists(), name)
            config = (data / "config.yaml").read_text(encoding="utf-8")
            self.assertIn('time: "1s"', config)
            self.assertIn('memory: "256m"', config)
            self.assertIn("subtasks:", config)
            self.assertIn("  - id: 1", config)
            self.assertIn("    score: 30", config)
            self.assertIn("    score: 70", config)
            self.assertIn("    if: [1]", config)
            self.assertIn("      - input: data1-1.in", config)
            self.assertIn("        output: data1-1.out", config)
            self.assertIn("      - input: data2-1.in", config)
            self.assertEqual(t.config_path, data / "config.yaml")

            zip_path = data / "data.zip"
            self.assertTrue(zip_path.exists())
            with zipfile.ZipFile(zip_path) as archive:
                names = set(archive.namelist())
            self.assertIn("config.yaml", names)
            self.assertIn("data1-1.in", names)
            self.assertIn("data2-1.out", names)

    def test_missing_score(self):
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            std = write_std(base, SUM_STD)
            t = TestData(base / "testdata", std=std, verbose=False, format="hydro")
            t.subtask(1)
            t.add_case(1, lambda w: w.line(1), subtask=1)
            with self.assertRaises(ValueError):
                t.run()
            self.assertFalse((base / "testdata" / "data1-1.in").exists())

    def test_ungrouped_case(self):
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            std = write_std(base, SUM_STD)
            t = TestData(base / "testdata", std=std, verbose=False, format="hydro")
            t.subtask(1, score=100)
            t.add_case(1, lambda w: w.line(1), subtask=1)
            t.add_case(2, lambda w: w.line(2))
            with self.assertRaises(ValueError):
                t.run()

    def test_global_only_config(self):
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            std = write_std(base, SUM_STD)
            t = TestData(
                base / "testdata",
                std=std,
                prefix="data",
                verbose=False,
                format="hydro",
                time_limit=2,
                hydro_config={"checker_type": "testlib"},
            )
            t.add_case(1, lambda w: w.line(1))
            t.run()
            config = (base / "testdata" / "config.yaml").read_text(encoding="utf-8")
            self.assertIn('time: "2s"', config)
            self.assertIn("checker_type: testlib", config)
            self.assertNotIn("subtasks", config)
            self.assertTrue((base / "testdata" / "data1.in").exists())

    def test_subtask_auto_create_then_score(self):
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            std = write_std(base, SUM_STD)
            t = TestData(base / "testdata", std=std, verbose=False, format="hydro")

            @t.case(1, subtask=1)
            def _(w):
                w.line(1)

            t.subtask(1, score=100)
            t.run()
            config = (base / "testdata" / "config.yaml").read_text(encoding="utf-8")
            self.assertIn("score: 100", config)


class AutoCompileTest(unittest.TestCase):
    @unittest.skipUnless(shutil.which("g++") or shutil.which("clang++"), "需要 C++ 编译器")
    def test_cpp_auto_compile(self):
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            source = base / "std.cpp"
            source.write_text(
                "#include <iostream>\n"
                "int main(){int a,b;std::cin>>a>>b;std::cout<<a+b<<'\\n';}\n",
                encoding="utf-8",
            )
            t = TestData(base / "data", std=source, seed=1, verbose=False)

            @t.case(1)
            def _(w):
                w.line(2, 3)

            t.run()
            self.assertTrue((base / "std.exe").exists() or (base / "std").exists())
            self.assertEqual((base / "data" / "1.out").read_text(encoding="utf-8"), "5\n")


class LegacyTest(unittest.TestCase):
    def test_legacy_done(self):
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            std = write_std(base, SUM_ALL_STD)
            io = IO(2, prefix="data", std=str(std), save_path=str(base / "tmp"), debug=False)

            class T:
                def data_1(self, case_id):
                    io.writeln([1, 2, 3])

                def default(self, case_id):
                    io.writeln([case_id, case_id])

            io.done(T(), zip=True)
            tmp_dir = base / "tmp"
            self.assertEqual((tmp_dir / "data1.in").read_text(), "1 2 3\n")
            self.assertEqual((tmp_dir / "data1.out").read_text(), "6\n")
            self.assertEqual((tmp_dir / "data2.in").read_text(), "2 2\n")
            self.assertEqual((tmp_dir / "data2.out").read_text(), "4\n")
            self.assertTrue((tmp_dir / "data.zip").exists())
            self.assertEqual(len(io.FILES), 4)

    def test_write_outside_done(self):
        io = IO(1, std="std", save_path="tmp", debug=False)
        with self.assertRaises(RuntimeError):
            io.writeln(1)


if __name__ == "__main__":
    unittest.main()
