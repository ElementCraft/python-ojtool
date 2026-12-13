"""
Hydro 子任务样例。

生成的目录结构：

    samples/testdata/hydro/
        config.yaml
        data1-1.in / data1-1.out
        ...
        data3-2.in / data3-2.out
        data.zip

把 testdata 目录（或 data.zip）导入 Hydro 即可识别三个子任务。
"""

from pathlib import Path

from ojtool import TestData, rand


BASE = Path(__file__).resolve().parent

t = TestData(
    BASE / "testdata" / "hydro",
    std=BASE / "std.py",
    seed=2025,
    format="hydro",             # 生成 Hydro 的 testdata/config.yaml
    time_limit=1,               # 全局时间限制 1s
    memory_limit=256,           # 全局内存限制 256MB
    verbose=True,
    timeout=5,
)

# 子任务 id、分值、依赖关系与 Hydro config.yaml 中的 subtasks 对应。
t.subtask(1, score=20, name="n <= 10")
t.subtask(2, score=30, name="n <= 1000", depends=[1])
t.subtask(3, score=50, name="n <= 100000", depends=[2])


def write_random(w, n, lo=-10**9, hi=10**9):
    w.line(n)
    w.line(rand.ints(n, lo, hi))


@t.case(1, subtask=1, name="小数据-随机")
def _(w):
    write_random(w, rand.int(1, 10), -20, 20)


@t.case(2, subtask=1, name="小数据-全负")
def _(w):
    n = rand.int(1, 10)
    w.line(n)
    w.line(rand.ints(n, -20, -1))


@t.case(3, subtask=2, name="中数据-随机")
def _(w):
    write_random(w, rand.int(100, 1000), -10**6, 10**6)


@t.case(4, subtask=2, name="中数据-有正有负")
def _(w):
    n = rand.int(100, 1000)
    w.line(n)
    half = rand.int(1, n)
    values = rand.ints(half, 1, 10**6) + rand.ints(n - half, -10**6, -1)
    w.line(rand.shuffle(values))


@t.case(5, subtask=3, name="大数据-随机")
def _(w):
    write_random(w, rand.int(50_000, 100_000))


@t.case(6, subtask=3, name="大数据-全正")
def _(w):
    n = rand.int(50_000, 100_000)
    w.line(n)
    w.line(rand.ints(n, 1, 10**9))


if __name__ == "__main__":
    t.run(zip=True)
