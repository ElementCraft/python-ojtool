"""
新 API 快速开始：最大子段和。

运行方式（任选其一）：

    python samples/quickstart.py
    py -3.11 samples/quickstart.py

会生成 samples/testdata/flat/*.in 和 *.out。
"""

from pathlib import Path

from ojtool import TestData, rand


BASE = Path(__file__).resolve().parent

t = TestData(
    BASE / "testdata" / "flat",
    std=BASE / "std.cpp",       # 自动调用 g++ 编译，按源文件时间缓存
    seed=2025,                  # 固定种子，数据可复现
    timeout=5,
    verbose=True,
)


@t.case(1, name="样例")
def _(w):
    w.line(5)
    w.line([1, -2, 3, 4, -1])


@t.case(2, name="单个数")
def _(w):
    w.line(1)
    w.line([-7])


@t.case(3, name="全负数")
def _(w):
    n = rand.int(5, 10)
    w.line(n)
    w.line(rand.ints(n, -100, -1))


@t.case(4, name="随机小数据")
def _(w):
    n = rand.int(1, 20)
    w.line(n)
    w.line(rand.ints(n, -50, 50))


@t.case(5, name="随机大数据")
def _(w):
    n = 2000
    w.line(n)
    w.line(rand.ints(n, -10**9, 10**9))


@t.case(6, name="全正数")
def _(w):
    n = rand.int(10, 30)
    w.line(n)
    w.line(rand.ints(n, 1, 100))


if __name__ == "__main__":
    t.run()
