"""
随机数据结构样例：矩阵、图、树、完全二叉树、数列。

运行后生成 samples/testdata/structures/*.in 和 *.out。
标程 token_std.py 只统计所有整数的个数与总和，用来演示自动生成输出。
"""

from pathlib import Path

from ojtool import BinaryTree, Matrix, Seq, TestData, Tree, rand


BASE = Path(__file__).resolve().parent

t = TestData(
    BASE / "testdata" / "structures",
    std=BASE / "token_std.py",
    seed=42,
    verbose=True,
)


@t.case(1, name="矩阵")
def _(w):
    n, m = rand.int(2, 5), rand.int(2, 5)
    w.line(n, m)
    w.lines(Matrix.random(n, m, -100, 100))


@t.case(2, name="无向连通图")
def _(w):
    n = rand.int(2, 20)
    graph = rand.graph(n, rand.int(n - 1, min(n * (n - 1) // 2, 3 * n)), connected=True)
    w.line(graph.n, len(graph.edges))
    w.lines(graph.edges)


@t.case(3, name="随机树（父节点数组）")
def _(w):
    n = rand.int(2, 20)
    tree = Tree.random(n, "random")
    w.line(n)
    # parent_array()[0] 是占位，[1] 是根的父亲，[2:] 是节点 2..n 的父亲
    w.line(tree.parent_array()[2:])


@t.case(4, name="完全二叉树（左右孩子）")
def _(w):
    n = rand.int(1, 15)
    tree = BinaryTree.complete(n)
    left, right = tree.left_array(), tree.right_array()
    w.line(n)
    for node in range(1, n + 1):
        w.line(left[node], right[node])


@t.case(5, name="斐波那契数列")
def _(w):
    n = rand.int(5, 15)
    fib = Seq.fibonacci(1, 1)
    w.line(n)
    w.line(fib.take(n))


@t.case(6, name="DAG")
def _(w):
    n = rand.int(5, 15)
    m = rand.int(n - 1, n * (n - 1) // 2)
    graph = rand.dag(n, m, connected=True)
    w.line(n, m)
    w.lines(graph.edges)


if __name__ == "__main__":
    t.run()
