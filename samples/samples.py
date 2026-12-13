"""
旧版 IO API 兼容样例。

运行后生成 samples/tmp/1.in、1.out、2.in、2.out。
新代码建议参考 quickstart.py 使用 TestData。
"""

from ojtool import IO
from ojtool.utils import prime


io = IO(2, std="std.py", save_path="tmp/")


class Task:
    def data_1(self, case_id):
        values = prime(1, 20)
        io.writeln(len(values))
        io.writeln(values)

    def default(self, case_id):
        n = 10
        io.writeln(n)
        io.writeln([i - 5 for i in range(n)])


if __name__ == "__main__":
    io.done(Task())
