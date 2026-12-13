"""
常用数据结构与随机结构生成器。

- ``Seq``：带记忆化的序列，适合递推数列；
- ``Matrix``：矩阵容器；
- ``Graph`` / ``Tree`` / ``BinaryTree``：图、树、二叉树。

图的节点编号默认从 1 开始（``base=1``），与绝大多数 OJ 题目一致；
需要 0-based 时传 ``base=0``。
"""

from __future__ import annotations

import inspect
import random
from collections import deque
from typing import Any, Callable, Dict, Iterable, List, Optional, Sequence, Set, Tuple, TypeVar, Union


T = TypeVar("T")


# ----------------------------------------------------------------------
# Seq
# ----------------------------------------------------------------------
class Seq:
    """带记忆化的序列生成器。

    参数:
        func: 计算函数，签名为 ``func(i, get)``；``get(j)`` 可获取第 j 项。
              也接受只接收 ``i`` 的一元函数。
        initData: 初始数据，可以是列表、元组或 ``{下标: 值}`` 字典。

    示例::

        fib = Seq(lambda i, get: get(i - 1) + get(i - 2), [0, 1])
        fib.get(10)          # 55
        fib.getrange(0, 5)   # [0, 1, 1, 2, 3, 5]
    """

    def __init__(
        self,
        func: Callable[..., T],
        initData: Union[Sequence[T], Dict[int, T]] = (),
    ) -> None:
        if not callable(func):
            raise TypeError("Seq 的 func 必须可调用")
        self.func = func
        self._binary = self._accepts_two_args(func)
        if isinstance(initData, dict):
            self.data: Dict[int, T] = dict(initData)
        elif isinstance(initData, (list, tuple)):
            self.data = dict(enumerate(initData))
        else:
            raise TypeError("Seq 的 initData 必须是 list、tuple 或 dict")

    @staticmethod
    def _accepts_two_args(func: Callable[..., Any]) -> bool:
        try:
            parameters = inspect.signature(func).parameters.values()
        except (TypeError, ValueError):
            # 内置函数等无法获取签名时，按旧版二元函数处理。
            return True
        positional = 0
        for parameter in parameters:
            if parameter.kind == inspect.Parameter.VAR_POSITIONAL:
                return True
            if parameter.kind in (
                inspect.Parameter.POSITIONAL_ONLY,
                inspect.Parameter.POSITIONAL_OR_KEYWORD,
            ):
                positional += 1
        return positional >= 2

    def get(self, index: int) -> T:
        """获取第 ``index`` 项，不存在时计算并缓存。"""
        index = int(index)
        if index not in self.data:
            if self._binary:
                value = self.func(index, self.get)
            else:
                value = self.func(index)
            self.data[index] = value
        return self.data[index]

    def getrange(self, start: int, end: int) -> List[T]:
        """获取闭区间 ``[start, end]`` 的序列值。"""
        start, end = int(start), int(end)
        if start > end:
            start, end = end, start
        return [self.get(i) for i in range(start, end + 1)]

    def take(self, count: int, start: int = 0) -> List[T]:
        """从 ``start`` 开始取 ``count`` 项。"""
        count = int(count)
        if count < 0:
            raise ValueError("count 不能为负数")
        return [self.get(start + i) for i in range(count)]

    @classmethod
    def from_list(cls, values: Sequence[T]) -> "Seq[T]":
        return cls(lambda i, get: values[i], values)

    @classmethod
    def from_func(cls, func: Callable[[int], T]) -> "Seq[T]":
        return cls(lambda i, get: func(i))

    @classmethod
    def arithmetic(cls, first: T, difference: T) -> "Seq[T]":
        """等差数列：a(i) = first + i * difference。"""
        return cls(lambda i, get: first + i * difference, [first])

    @classmethod
    def geometric(cls, first: T, ratio: T) -> "Seq[T]":
        """等比数列：a(i) = first * ratio^i。"""
        return cls(lambda i, get: first if i == 0 else get(i - 1) * ratio, [first])

    @classmethod
    def fibonacci(cls, a: T = 0, b: T = 1) -> "Seq[T]":
        """斐波那契型数列：前两项为 a、b。"""
        return cls(lambda i, get: get(i - 1) + get(i - 2), [a, b])

    def __getitem__(self, index: Union[int, slice]) -> Any:
        if isinstance(index, slice):
            start = 0 if index.start is None else index.start
            stop = index.stop
            if stop is None:
                raise ValueError("Seq 是无限序列，切片需要指定 stop")
            step = 1 if index.step is None else index.step
            return [self.get(i) for i in range(start, stop, step)]
        return self.get(index)

    def __call__(self, index: int) -> T:
        return self.get(index)

    def __contains__(self, index: int) -> bool:
        return int(index) in self.data

    def __repr__(self) -> str:  # pragma: no cover - 仅调试展示
        return f"Seq(cached={len(self.data)})"


# ----------------------------------------------------------------------
# Matrix
# ----------------------------------------------------------------------
class Matrix(list):
    """二维矩阵容器，行本身也是 list。"""

    def __init__(self, rows: Iterable[Iterable[Any]] = ()) -> None:
        super().__init__([list(row) for row in rows])

    @property
    def row_count(self) -> int:
        return len(self)

    @property
    def col_count(self) -> int:
        return len(self[0]) if self else 0

    # 简写别名
    @property
    def n(self) -> int:
        return self.row_count

    @property
    def m(self) -> int:
        return self.col_count

    @classmethod
    def filled(cls, n: int, m: int, value: Any = 0) -> "Matrix":
        n, m = int(n), int(m)
        return cls([[value] * m for _ in range(n)])

    @classmethod
    def random(
        cls,
        n: int,
        m: int,
        lo: int = 0,
        hi: int = 100,
        *,
        rng: Optional[random.Random] = None,
    ) -> "Matrix":
        generator = rng or random
        lo, hi = int(lo), int(hi)
        if lo > hi:
            lo, hi = hi, lo
        return cls([[generator.randint(lo, hi) for _ in range(int(m))] for _ in range(int(n))])

    @classmethod
    def random_float(
        cls,
        n: int,
        m: int,
        lo: float = 0.0,
        hi: float = 1.0,
        ndigits: Optional[int] = None,
        *,
        rng: Optional[random.Random] = None,
    ) -> "Matrix":
        generator = rng or random
        if lo > hi:
            lo, hi = hi, lo
        n, m = int(n), int(m)
        if ndigits is None:
            return cls([[generator.uniform(lo, hi) for _ in range(m)] for _ in range(n)])
        return cls(
            [[round(generator.uniform(lo, hi), ndigits) for _ in range(m)] for _ in range(n)]
        )

    @classmethod
    def from_function(cls, n: int, m: int, func: Callable[[int, int], Any]) -> "Matrix":
        return cls([[func(i, j) for j in range(int(m))] for i in range(int(n))])

    @classmethod
    def identity(cls, n: int, value: Any = 1, zero: Any = 0) -> "Matrix":
        n = int(n)
        return cls([[value if i == j else zero for j in range(n)] for i in range(n)])

    @classmethod
    def symmetric(
        cls,
        n: int,
        lo: int = 0,
        hi: int = 100,
        *,
        rng: Optional[random.Random] = None,
    ) -> "Matrix":
        """生成对称矩阵（对角元也随机）。"""
        generator = rng or random
        lo, hi = int(lo), int(hi)
        if lo > hi:
            lo, hi = hi, lo
        n = int(n)
        mat = cls.filled(n, n)
        for i in range(n):
            for j in range(i, n):
                v = generator.randint(lo, hi)
                mat[i][j] = v
                mat[j][i] = v
        return mat

    def transpose(self) -> "Matrix":
        if not self:
            return Matrix()
        return Matrix(zip(*self))

    def flatten(self) -> List[Any]:
        return [item for row in self for item in row]

    def copy(self) -> "Matrix":
        return Matrix(self)

    def __repr__(self) -> str:  # pragma: no cover - 仅调试展示
        return f"Matrix({list(self)!r})"


# ----------------------------------------------------------------------
# Graph
# ----------------------------------------------------------------------
class Graph:
    """简单图/有向图容器。

    默认节点编号为 ``1..n``。边会保持插入顺序。

    参数:
        n: 节点数。
        directed: 是否为有向图。
        base: 节点编号起点，默认 1。
        weighted: 边是否带权。
        multigraph: 是否允许重边。
        self_loops: 是否允许自环。
    """

    def __init__(
        self,
        n: int,
        *,
        directed: bool = False,
        base: int = 1,
        weighted: bool = False,
        multigraph: bool = False,
        self_loops: bool = False,
    ) -> None:
        n = int(n)
        if n < 0:
            raise ValueError("节点数不能为负数")
        self.n = n
        self.directed = bool(directed)
        self.base = int(base)
        self.weighted = bool(weighted)
        self.multigraph = bool(multigraph)
        self.self_loops = bool(self_loops)
        self._adj: List[Set[int]] = [set() for _ in range(n)]
        self._radj: List[Set[int]] = [set() for _ in range(n)]
        self._edges: List[Tuple[Any, ...]] = []
        self._edge_keys: Set[Tuple[int, ...]] = set()

    # ------------------------------ 基本操作 ------------------------------
    def _index(self, label: int) -> int:
        try:
            idx = int(label) - self.base
        except (TypeError, ValueError):
            raise ValueError(f"非法节点编号: {label!r}") from None
        if idx < 0 or idx >= self.n:
            raise ValueError(f"节点编号 {label} 超出范围 [{self.base}, {self.base + self.n - 1}]")
        return idx

    def _label(self, index: int) -> int:
        return index + self.base

    def _edge_key(self, u: int, v: int) -> Tuple[int, ...]:
        if self.directed:
            return (u, v)
        return (u, v) if u <= v else (v, u)

    def _try_add_edge(self, u: Any, v: Any, weight: Optional[Any] = None) -> bool:
        """内部使用：尝试加边，重复边/自环返回 False。"""
        ui, vi = self._index(u), self._index(v)
        if ui == vi and not self.self_loops:
            return False
        key = self._edge_key(ui, vi)
        if not self.multigraph and key in self._edge_keys:
            return False
        self._edge_keys.add(key)
        self._adj[ui].add(vi)
        self._radj[vi].add(ui)
        if not self.directed:
            self._adj[vi].add(ui)
            self._radj[ui].add(vi)
        if self.weighted:
            self._edges.append((self._label(ui), self._label(vi), weight))
        else:
            self._edges.append((self._label(ui), self._label(vi)))
        return True

    def add_edge(self, u: int, v: int, weight: Optional[Any] = None) -> "Graph":
        """添加一条边，返回 self 以便链式调用。"""
        if self.weighted and weight is None:
            raise ValueError("这是带权图，add_edge 需要提供 weight")
        if not self.weighted and weight is not None:
            raise ValueError("这是无权图，请用 Graph(..., weighted=True) 创建带权图")
        ui, vi = self._index(u), self._index(v)
        if ui == vi and not self.self_loops:
            raise ValueError("当前图不允许自环")
        key = self._edge_key(ui, vi)
        if not self.multigraph and key in self._edge_keys:
            raise ValueError(f"重复边: ({u}, {v})")
        self._try_add_edge(u, v, weight)
        return self

    def add_edges(self, edges: Iterable[Sequence[Any]]) -> "Graph":
        for edge in edges:
            if len(edge) >= 3:
                self.add_edge(edge[0], edge[1], edge[2])
            else:
                self.add_edge(edge[0], edge[1])
        return self

    @property
    def edges(self) -> List[Tuple[Any, ...]]:
        return list(self._edges)

    def has_edge(self, u: int, v: int) -> bool:
        ui, vi = self._index(u), self._index(v)
        return vi in self._adj[ui]

    def neighbors(self, v: int) -> List[int]:
        return sorted(self._label(i) for i in self._adj[self._index(v)])

    def degree(self, v: int) -> int:
        return len(self._adj[self._index(v)])

    def in_degree(self, v: int) -> int:
        return len(self._radj[self._index(v)])

    def adjacency(self, *, pad: bool = False) -> List[List[int]]:
        """返回邻接表。

        默认返回 ``n`` 个列表，按节点顺序排列，适合直接逐行写入。
        ``pad=True`` 时按节点编号补前置空位（``base=1`` 会补下标 0），
        便于用 ``adj[v]`` 直接访问。
        """
        result: List[List[int]] = [[] for _ in range(self.base)] if pad else []
        for i in range(self.n):
            result.append(sorted(self._label(j) for j in self._adj[i]))
        return result

    @property
    def connected(self) -> bool:
        """无向图是否连通；有向图判断弱连通。"""
        if self.n <= 1:
            return True
        seen = {0}
        queue = deque([0])
        while queue:
            u = queue.popleft()
            neighbors = set(self._adj[u]) | set(self._radj[u])
            for v in neighbors:
                if v not in seen:
                    seen.add(v)
                    queue.append(v)
        return len(seen) == self.n

    # 语义别名
    is_connected = connected

    @property
    def is_tree(self) -> bool:
        return (
            not self.directed
            and self.n > 0
            and len(self._edges) == self.n - 1
            and self.connected
        )

    def __len__(self) -> int:
        return self.n

    def __repr__(self) -> str:  # pragma: no cover - 仅调试展示
        kind = "DiGraph" if self.directed else "Graph"
        return f"{kind}(n={self.n}, m={len(self._edges)}, base={self.base})"

    # ------------------------------ 随机图 ------------------------------
    @staticmethod
    def _rand_weight(generator: random.Random, weight_range: Tuple[int, int]) -> int:
        lo, hi = int(weight_range[0]), int(weight_range[1])
        if lo > hi:
            lo, hi = hi, lo
        return generator.randint(lo, hi)

    @classmethod
    def random(
        cls,
        n: int,
        m: int,
        *,
        directed: bool = False,
        connected: bool = False,
        weighted: bool = False,
        weight_range: Tuple[int, int] = (1, 10),
        multigraph: bool = False,
        self_loops: bool = False,
        base: int = 1,
        rng: Optional[random.Random] = None,
    ) -> "Graph":
        """随机生成一个图。

        无向图默认不允许自环和重边；``connected=True`` 时会先随机生成一棵生成树，
        有向图则保证从 ``base`` 号节点可以到达所有节点。
        """
        n, m = int(n), int(m)
        generator = rng or random
        if n < 0 or m < 0:
            raise ValueError("n、m 不能为负数")
        if n == 0 and m > 0:
            raise ValueError("没有节点时无法生成边")
        if not multigraph:
            if self_loops:
                max_edges = n * n if directed else n * (n + 1) // 2
            else:
                max_edges = n * (n - 1) if directed else n * (n - 1) // 2
            if m > max_edges:
                raise ValueError(
                    f"{n} 个节点的{'有向' if directed else '无向'}简单图最多 {max_edges} 条边"
                )
        if connected and n > 1 and m < n - 1:
            raise ValueError("连通图至少需要 n - 1 条边")

        graph = cls(
            n,
            directed=directed,
            base=base,
            weighted=weighted,
            multigraph=multigraph,
            self_loops=self_loops,
        )
        remaining = m

        def weight() -> Optional[int]:
            return cls._rand_weight(generator, weight_range) if weighted else None

        # 先构造连通骨架。
        if connected and n > 1:
            for v in range(1, n):
                # parent -> v，保证根节点可达所有节点（无向图即连通）。
                u = generator.randrange(0, v)
                graph._try_add_edge(graph._label(u), graph._label(v), weight())
                remaining -= 1
        if remaining <= 0:
            return graph

        added = 0
        if (
            not multigraph
            and n <= 2000
            and (n * n <= 2_000_000 or m > (n * (n - 1)) // 8)
        ):
            # 稠密图：枚举可能的边并打乱，避免反复随机撞重复。
            candidates: List[Tuple[int, int]] = []
            for u in range(n):
                if directed:
                    v_start = 0
                else:
                    v_start = u if self_loops else u + 1
                for v in range(v_start, n):
                    if u == v and not self_loops:
                        continue
                    if graph._edge_key(u, v) in graph._edge_keys:
                        continue
                    candidates.append((u, v))
            generator.shuffle(candidates)
            for u, v in candidates:
                if added >= remaining:
                    break
                if graph._try_add_edge(graph._label(u), graph._label(v), weight()):
                    added += 1
        else:
            attempts = 0
            max_attempts = max(10_000, remaining * 100)
            while added < remaining and attempts < max_attempts:
                attempts += 1
                u = generator.randrange(n)
                v = generator.randrange(n)
                if graph._try_add_edge(graph._label(u), graph._label(v), weight()):
                    added += 1

        if added < remaining:
            raise ValueError(f"无法生成 {m} 条不重复的边，请检查 n、m 是否合法")
        return graph

    @classmethod
    def random_dag(
        cls,
        n: int,
        m: int,
        *,
        connected: bool = False,
        weighted: bool = False,
        weight_range: Tuple[int, int] = (1, 10),
        base: int = 1,
        rng: Optional[random.Random] = None,
    ) -> "Graph":
        """随机生成有向无环图（边按随机拓扑序从前指向后）。"""
        n, m = int(n), int(m)
        generator = rng or random
        if n < 0 or m < 0:
            raise ValueError("n、m 不能为负数")
        if m > n * (n - 1) // 2:
            raise ValueError(f"{n} 个节点的 DAG 最多 {n * (n - 1) // 2} 条边")
        if connected and n > 1 and m < n - 1:
            raise ValueError("连通 DAG 至少需要 n - 1 条边")
        graph = cls(n, directed=True, base=base, weighted=weighted)
        perm = list(range(n))
        generator.shuffle(perm)

        def weight() -> Optional[int]:
            return cls._rand_weight(generator, weight_range) if weighted else None

        remaining = m
        if connected and n > 1:
            # 沿拓扑序连成一条链，保证从第一个点可达所有点。
            for i in range(n - 1):
                graph._try_add_edge(graph._label(perm[i]), graph._label(perm[i + 1]), weight())
                remaining -= 1

        total_possible = n * (n - 1) // 2
        if remaining > 0 and n <= 2000 and (
            total_possible <= 2_000_000 or remaining > total_possible // 4
        ):
            # 稠密 DAG：枚举所有前向边再抽样，避免大量重复尝试。
            candidates = []
            for i in range(n):
                for j in range(i + 1, n):
                    if graph._edge_key(perm[i], perm[j]) in graph._edge_keys:
                        continue
                    candidates.append((perm[i], perm[j]))
            generator.shuffle(candidates)
            for u, v in candidates:
                if remaining <= 0:
                    break
                if graph._try_add_edge(graph._label(u), graph._label(v), weight()):
                    remaining -= 1
        else:
            attempts = 0
            while remaining > 0 and attempts < max(10_000, remaining * 200):
                attempts += 1
                i = generator.randrange(n)
                j = generator.randrange(n)
                if i == j:
                    continue
                if i > j:
                    i, j = j, i
                if graph._try_add_edge(graph._label(perm[i]), graph._label(perm[j]), weight()):
                    remaining -= 1
        if remaining > 0:
            raise ValueError(f"无法生成 {m} 条不重复的 DAG 边")
        return graph

    @classmethod
    def random_bipartite(
        cls,
        n_left: int,
        n_right: int,
        m: int,
        *,
        weighted: bool = False,
        weight_range: Tuple[int, int] = (1, 10),
        base: int = 1,
        rng: Optional[random.Random] = None,
    ) -> "Graph":
        """随机生成二分图，左部编号 base..base+n_left-1，右部紧接着排。"""
        n_left, n_right, m = int(n_left), int(n_right), int(m)
        generator = rng or random
        if n_left < 0 or n_right < 0 or m < 0:
            raise ValueError("n_left、n_right、m 不能为负数")
        if m > n_left * n_right:
            raise ValueError(f"二分图最多 {n_left * n_right} 条边")
        graph = cls(n_left + n_right, base=base, weighted=weighted)
        if m == 0 or n_left == 0 or n_right == 0:
            return graph
        left = list(range(base, base + n_left))
        right = list(range(base + n_left, base + n_left + n_right))
        total = n_left * n_right

        def weight() -> Optional[int]:
            return cls._rand_weight(generator, weight_range) if weighted else None

        if total <= 2_000_000 or m > total // 4:
            # 稠密/中小规模：枚举后抽样，避免重复尝试。
            candidates = [(u, v) for u in left for v in right]
            generator.shuffle(candidates)
            for u, v in candidates[:m]:
                graph._try_add_edge(u, v, weight())
        else:
            added = 0
            attempts = 0
            max_attempts = max(10_000, m * 100)
            while added < m and attempts < max_attempts:
                attempts += 1
                u = generator.choice(left)
                v = generator.choice(right)
                if graph._try_add_edge(u, v, weight()):
                    added += 1
            if added < m:
                raise ValueError(f"无法生成 {m} 条不重复的二分图边")
        return graph


# ----------------------------------------------------------------------
# Tree
# ----------------------------------------------------------------------
class Tree(Graph):
    """无向树容器。节点编号默认 1..n。"""

    def __init__(self, n: int, *, base: int = 1, weighted: bool = False) -> None:
        super().__init__(
            n, directed=False, base=base, weighted=weighted, multigraph=False, self_loops=False
        )

    @classmethod
    def random(
        cls,
        n: int,
        kind: str = "random",
        *,
        weighted: bool = False,
        weight_range: Tuple[int, int] = (1, 10),
        base: int = 1,
        rng: Optional[random.Random] = None,
    ) -> "Tree":
        """随机生成树。

        ``kind`` 可选：
        - ``"random"``：每个点随机连向之前的某个点；
        - ``"chain"``：链；
        - ``"star"``：菊花（星形）；
        - ``"binary"``：完全二叉树形态（按堆式编号）。
        """
        n = int(n)
        if n < 0:
            raise ValueError("节点数不能为负数")
        generator = rng or random
        tree = cls(n, base=base, weighted=weighted)
        if n <= 1:
            return tree
        if kind not in ("random", "chain", "star", "binary"):
            raise ValueError(f"未知的树类型: {kind!r}")

        for v in range(1, n):
            if kind == "chain":
                u = v - 1
            elif kind == "star":
                u = 0
            elif kind == "binary":
                u = (v - 1) // 2
            else:
                u = generator.randrange(0, v)
            weight = cls._rand_weight(generator, weight_range) if weighted else None
            tree._try_add_edge(tree._label(u), tree._label(v), weight)
        return tree

    @classmethod
    def chain(cls, n: int, **kwargs: Any) -> "Tree":
        return cls.random(n, "chain", **kwargs)

    @classmethod
    def star(cls, n: int, **kwargs: Any) -> "Tree":
        return cls.random(n, "star", **kwargs)

    @classmethod
    def binary(cls, n: int, **kwargs: Any) -> "Tree":
        return cls.random(n, "binary", **kwargs)

    @classmethod
    def from_parents(
        cls,
        parents: Sequence[int],
        *,
        base: int = 1,
        weighted: bool = False,
        weights: Optional[Sequence[int]] = None,
        rng: Optional[random.Random] = None,
    ) -> "Tree":
        """由 ``[p_2, p_3, ..., p_n]`` 形式的父节点数组建树。

        ``parents[i]`` 表示节点 ``base + 1 + i`` 的父节点。
        """
        n = len(parents) + 1
        tree = cls(n, base=base, weighted=weighted)
        generator = rng or random
        for i, parent in enumerate(parents):
            child = base + 1 + i
            weight = None
            if weighted:
                weight = weights[i] if weights is not None else generator.randint(1, 10)
            tree._try_add_edge(parent, child, weight)
        return tree

    # ------------------------------ 遍历 ------------------------------
    def _bfs_order(self, root: Optional[int] = None) -> List[int]:
        if self.n == 0:
            return []
        root_idx = 0 if root is None else self._index(root)
        order: List[int] = []
        seen = {root_idx}
        queue = deque([root_idx])
        while queue:
            u = queue.popleft()
            order.append(u)
            for v in sorted(self._adj[u]):
                if v not in seen:
                    seen.add(v)
                    queue.append(v)
        return order

    def level_order(self, root: Optional[int] = None) -> List[int]:
        return [self._label(i) for i in self._bfs_order(root)]

    def preorder(self, root: Optional[int] = None) -> List[int]:
        if self.n == 0:
            return []
        start = 0 if root is None else self._index(root)
        order: List[int] = []
        stack = [start]
        seen = set()
        while stack:
            u = stack.pop()
            if u in seen:
                continue
            seen.add(u)
            order.append(self._label(u))
            for v in sorted(self._adj[u], reverse=True):
                if v not in seen:
                    stack.append(v)
        return order

    def postorder(self, root: Optional[int] = None) -> List[int]:
        if self.n == 0:
            return []
        start = 0 if root is None else self._index(root)
        order: List[int] = []
        stack = [(start, False)]
        seen = set()
        while stack:
            u, visited = stack.pop()
            if visited:
                order.append(self._label(u))
                continue
            if u in seen:
                continue
            seen.add(u)
            stack.append((u, True))
            for v in sorted(self._adj[u], reverse=True):
                if v not in seen:
                    stack.append((v, False))
        return order

    def parent_array(self, root: Optional[int] = None) -> List[int]:
        """返回与节点编号对齐的父节点数组；根的父亲为 0。"""
        if self.n == 0:
            return [0] if self.base == 1 else []
        root_idx = 0 if root is None else self._index(root)
        parent = [0] * (self.n + 1) if self.base == 1 else [-1] * self.n
        seen = {root_idx}
        queue = deque([root_idx])
        while queue:
            u = queue.popleft()
            for v in sorted(self._adj[u]):
                if v not in seen:
                    seen.add(v)
                    queue.append(v)
                    parent[self._label(v)] = self._label(u)
        return parent

    def depths(self, root: Optional[int] = None) -> List[int]:
        """返回每个节点到根的距离，下标与节点编号对齐。"""
        if self.n == 0:
            return []
        root_idx = 0 if root is None else self._index(root)
        depth = [0] * (self.n + 1) if self.base == 1 else [0] * self.n
        seen = {root_idx}
        queue = deque([(root_idx, 0)])
        while queue:
            u, d = queue.popleft()
            depth[self._label(u)] = d
            for v in sorted(self._adj[u]):
                if v not in seen:
                    seen.add(v)
                    queue.append((v, d + 1))
        return depth

    def height(self, root: Optional[int] = None) -> int:
        depths = self.depths(root)
        return max(depths) if depths else 0


# ----------------------------------------------------------------------
# BinaryTree
# ----------------------------------------------------------------------
class BinaryTree:
    """二叉树容器，节点编号默认 1..n，空节点用 0 表示。

    内部用 -1 表示空，避免与编号为 1 的根节点混淆。
    """

    def __init__(self, n: int, *, base: int = 1) -> None:
        n = int(n)
        if n < 0:
            raise ValueError("节点数不能为负数")
        self.n = n
        self.base = int(base)
        self._left = [-1] * n       # 内部下标 -> 子节点内部下标，-1 表示空
        self._right = [-1] * n
        self._parent = [-1] * n
        self._edges: List[Tuple[int, int]] = []

    # ------------------------------ 构建 ------------------------------
    def _index(self, label: int) -> int:
        idx = int(label) - self.base
        if idx < 0 or idx >= self.n:
            raise ValueError(f"节点编号 {label} 超出范围")
        return idx

    def _label(self, index: int) -> int:
        return index + self.base

    def add_child(self, parent: int, child: int, side: str) -> "BinaryTree":
        pi, ci = self._index(parent), self._index(child)
        if pi == ci:
            raise ValueError("不能把节点连到自己")
        if self._parent[ci] != -1:
            raise ValueError(f"节点 {child} 已经有父节点")
        if side == "left":
            if self._left[pi] != -1:
                raise ValueError(f"节点 {parent} 的左孩子已存在")
            self._left[pi] = ci
        elif side == "right":
            if self._right[pi] != -1:
                raise ValueError(f"节点 {parent} 的右孩子已存在")
            self._right[pi] = ci
        else:
            raise ValueError("side 必须是 'left' 或 'right'")
        self._parent[ci] = pi
        self._edges.append((parent, child))
        return self

    @classmethod
    def random(cls, n: int, *, base: int = 1, rng: Optional[random.Random] = None) -> "BinaryTree":
        """随机生成一棵二叉树（每个新节点接在随机空位上）。"""
        n = int(n)
        generator = rng or random
        tree = cls(n, base=base)
        available: List[int] = [0] if n > 0 else []
        for child_idx in range(1, n):
            if not available:
                break
            pos = generator.randrange(len(available))
            parent_idx = available[pos]
            if tree._left[parent_idx] == -1 and tree._right[parent_idx] == -1:
                side = generator.choice(("left", "right"))
            elif tree._left[parent_idx] == -1:
                side = "left"
            else:
                side = "right"
            tree.add_child(tree._label(parent_idx), tree._label(child_idx), side)
            if tree._left[parent_idx] != -1 and tree._right[parent_idx] != -1:
                available.pop(pos)
            if tree._left[child_idx] == -1 or tree._right[child_idx] == -1:
                available.append(child_idx)
        return tree

    @classmethod
    def complete(cls, n: int, *, base: int = 1) -> "BinaryTree":
        """按完全二叉树（堆式）编号生成。"""
        n = int(n)
        tree = cls(n, base=base)
        for child_idx in range(1, n):
            parent_idx = (child_idx - 1) // 2
            side = "left" if child_idx % 2 == 1 else "right"
            tree.add_child(tree._label(parent_idx), tree._label(child_idx), side)
        return tree

    @classmethod
    def chain(cls, n: int, *, side: str = "left", base: int = 1) -> "BinaryTree":
        """生成一条单链形态的二叉树。"""
        n = int(n)
        tree = cls(n, base=base)
        for child_idx in range(1, n):
            tree.add_child(tree._label(child_idx - 1), tree._label(child_idx), side)
        return tree

    # ------------------------------ 输出/遍历 ------------------------------
    @property
    def edges(self) -> List[Tuple[int, int]]:
        return list(self._edges)

    def left_array(self) -> List[int]:
        """返回左孩子数组，空节点为 0；base=1 时下标 0 为占位。"""
        if self.base == 1:
            arr = [0] * (self.n + 1)
            for i in range(self.n):
                arr[i + 1] = self._label(self._left[i]) if self._left[i] != -1 else 0
            return arr
        return [self._label(x) if x != -1 else -1 for x in self._left]

    def right_array(self) -> List[int]:
        if self.base == 1:
            arr = [0] * (self.n + 1)
            for i in range(self.n):
                arr[i + 1] = self._label(self._right[i]) if self._right[i] != -1 else 0
            return arr
        return [self._label(x) if x != -1 else -1 for x in self._right]

    def parent_array(self) -> List[int]:
        if self.base == 1:
            arr = [0] * (self.n + 1)
            for i in range(self.n):
                arr[i + 1] = self._label(self._parent[i]) if self._parent[i] != -1 else 0
            return arr
        return [self._label(x) if x != -1 else -1 for x in self._parent]

    def preorder(self) -> List[int]:
        if self.n == 0:
            return []
        result: List[int] = []
        stack = [0]
        while stack:
            idx = stack.pop()
            if idx == -1:
                continue
            result.append(self._label(idx))
            # 栈后进先出，先压右再压左
            stack.append(self._right[idx])
            stack.append(self._left[idx])
        return result

    def inorder(self) -> List[int]:
        if self.n == 0:
            return []
        result: List[int] = []
        stack: List[int] = []
        idx = 0
        while stack or idx != -1:
            while idx != -1:
                stack.append(idx)
                idx = self._left[idx]
            idx = stack.pop()
            result.append(self._label(idx))
            idx = self._right[idx]
        return result

    def postorder(self) -> List[int]:
        if self.n == 0:
            return []
        result: List[int] = []
        stack = [(0, False)]
        while stack:
            idx, visited = stack.pop()
            if idx == -1:
                continue
            if visited:
                result.append(self._label(idx))
                continue
            stack.append((idx, True))
            stack.append((self._right[idx], False))
            stack.append((self._left[idx], False))
        return result

    def level_order(self) -> List[int]:
        if self.n == 0:
            return []
        result: List[int] = []
        queue = deque([0])
        while queue:
            idx = queue.popleft()
            result.append(self._label(idx))
            if self._left[idx] != -1:
                queue.append(self._left[idx])
            if self._right[idx] != -1:
                queue.append(self._right[idx])
        return result

    def height(self) -> int:
        """树高（节点数），使用迭代避免深链递归溢出。"""
        if self.n == 0:
            return 0
        max_depth = 0
        stack = [(0, 1)]
        while stack:
            idx, depth = stack.pop()
            max_depth = max(max_depth, depth)
            if self._left[idx] != -1:
                stack.append((self._left[idx], depth + 1))
            if self._right[idx] != -1:
                stack.append((self._right[idx], depth + 1))
        return max_depth

    def __len__(self) -> int:
        return self.n

    def __repr__(self) -> str:  # pragma: no cover - 仅调试展示
        return f"BinaryTree(n={self.n}, base={self.base})"
