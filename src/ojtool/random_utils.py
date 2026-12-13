"""
随机数据生成工具。

统一使用 Python 标准库的 ``random`` 模块，因此可以：

- 用 ``rand.seed(2025)`` 手动固定种子；
- 由 :class:`ojtool.TestData` 在每个数据点开始前自动重新播种，保证可复现；
- 在数据点函数里直接使用标准库 ``random``，与这些工具共享同一个随机源。

示例::

    from ojtool import rand

    n = rand.int(1, 100)
    a = rand.ints(n, 1, 1_000, unique=True, sorted=True)
    g = rand.graph(n, n * 2, connected=True)
    t = rand.tree(n, kind="chain")
"""

from __future__ import annotations

import builtins as _builtins
import random as _random
from typing import Any, Iterable, List, Optional, Sequence, Tuple, Union

from .prime_utils import random_prime as _random_prime
from .prime_utils import random_primes as _random_primes
from .structures import BinaryTree, Graph, Matrix, Tree


ALPHABET_LOWERCASE = "abcdefghijklmnopqrstuvwxyz"
ALPHABET_UPPERCASE = "ABCDEFGHIJKLMNOPQRSTUVWXYZ"
ALPHABET = ALPHABET_UPPERCASE + ALPHABET_LOWERCASE
NUMBERS = "0123456789"


def seed(value: Any = None) -> None:
    """设置随机种子；传 ``None`` 时使用系统随机源重新播种。"""
    _random.seed(value)


# ----------------------------------------------------------------------
# 基础随机数
# ----------------------------------------------------------------------
def int(lo: int, hi: int) -> int:
    """返回闭区间 ``[lo, hi]`` 内的随机整数，自动处理大小关系。"""
    lo, hi = _builtins.int(lo), _builtins.int(hi)
    if lo > hi:
        lo, hi = hi, lo
    return _random.randint(lo, hi)


def float(lo: float = 0.0, hi: float = 1.0, ndigits: Optional[int] = None) -> float:
    """返回 ``[lo, hi]`` 内的随机浮点数，可选保留 ``ndigits`` 位小数。"""
    lo, hi = _builtins.float(lo), _builtins.float(hi)
    if lo > hi:
        lo, hi = hi, lo
    value = _random.uniform(lo, hi)
    return value if ndigits is None else round(value, ndigits)


def bool(p: float = 0.5) -> bool:
    """以概率 ``p`` 返回 True。"""
    if not 0.0 <= p <= 1.0:
        raise ValueError("概率 p 必须在 [0, 1] 内")
    return _random.random() < p


def normal(mu: float = 0.0, sigma: float = 1.0) -> float:
    """正态分布随机数。"""
    return _random.gauss(mu, sigma)


def number(digits: int, first_nonzero: bool = True) -> int:
    """生成恰好 ``digits`` 位的随机整数。

    ``first_nonzero=True``（默认）时最高位不为 0。
    """
    digits = _builtins.int(digits)
    if digits <= 0:
        raise ValueError("位数必须为正整数")
    if digits == 1 and not first_nonzero:
        return _random.randint(0, 9)
    first = _random.randint(1, 9) if first_nonzero else _random.randint(0, 9)
    if digits == 1:
        return first
    rest = "".join(_random.choices(NUMBERS, k=digits - 1))
    return _builtins.int(str(first) + rest)


# ----------------------------------------------------------------------
# 选择/排列
# ----------------------------------------------------------------------
def choice(population: Sequence[Any]) -> Any:
    """从序列中随机选一个元素。"""
    return _random.choice(population)


def choices(
    population: Sequence[Any],
    k: int = 1,
    *,
    weights: Optional[Sequence[float]] = None,
) -> List[Any]:
    """有放回地随机选 ``k`` 个元素，可指定权重。"""
    return _random.choices(list(population), weights=weights, k=_builtins.int(k))


def shuffle(items: Iterable[Any]) -> List[Any]:
    """打乱并返回列表；传入 list 时会原地打乱。"""
    values = items if isinstance(items, list) else list(items)
    _random.shuffle(values)
    return values


def permutation(n_or_values: Union[int, Sequence[Any]]) -> List[Any]:
    """返回随机排列。

    - 传整数 n：返回 ``1..n`` 的随机排列；
    - 传序列：返回该序列打乱后的副本。
    """
    if isinstance(n_or_values, _builtins.int):
        if n_or_values < 0:
            raise ValueError("n 不能为负数")
        values: List[Any] = list(range(1, n_or_values + 1))
    else:
        values = list(n_or_values)
    _random.shuffle(values)
    return values


# ----------------------------------------------------------------------
# 数组/字符串
# ----------------------------------------------------------------------
def ints(
    n: int,
    lo: int,
    hi: int,
    *,
    unique: bool = False,
    sorted: bool = False,
    reverse: bool = False,
) -> List[int]:
    """生成 ``n`` 个 ``[lo, hi]`` 内的随机整数。

    ``unique=True`` 时元素互不相同；``sorted=True`` 时升序；``reverse=True`` 时降序。
    """
    n = _builtins.int(n)
    lo, hi = _builtins.int(lo), _builtins.int(hi)
    if n < 0:
        raise ValueError("n 不能为负数")
    if lo > hi:
        lo, hi = hi, lo
    if unique:
        if hi - lo + 1 < n:
            raise ValueError(f"[{lo}, {hi}] 内不足 {n} 个不同整数")
        values = _random.sample(range(lo, hi + 1), n)
    else:
        values = [_random.randint(lo, hi) for _ in range(n)]
    if sorted or reverse:
        values.sort()
    if reverse:
        values.reverse()
    return values


# 语义别名
int_array = ints


def floats(
    n: int,
    lo: float = 0.0,
    hi: float = 1.0,
    *,
    ndigits: Optional[int] = None,
    sorted: bool = False,
    reverse: bool = False,
) -> List[float]:
    """生成 ``n`` 个 ``[lo, hi]`` 内的随机浮点数。"""
    n = _builtins.int(n)
    lo, hi = _builtins.float(lo), _builtins.float(hi)
    if n < 0:
        raise ValueError("n 不能为负数")
    if lo > hi:
        lo, hi = hi, lo
    values = [_random.uniform(lo, hi) for _ in range(n)]
    if ndigits is not None:
        values = [round(v, ndigits) for v in values]
    if sorted or reverse:
        values.sort()
    if reverse:
        values.reverse()
    return values


float_array = floats


def string(length: int, alphabet: str = ALPHABET_LOWERCASE) -> str:
    """生成长度为 ``length`` 的随机字符串。"""
    length = _builtins.int(length)
    if length < 0:
        raise ValueError("长度不能为负数")
    if not alphabet:
        raise ValueError("alphabet 不能为空")
    return "".join(_random.choices(alphabet, k=length))


def strings(
    n: int,
    length: int,
    alphabet: str = ALPHABET_LOWERCASE,
    *,
    unique: bool = False,
) -> List[str]:
    """生成 ``n`` 个随机字符串。"""
    n = _builtins.int(n)
    if n < 0:
        raise ValueError("n 不能为负数")
    if not unique:
        return [string(length, alphabet) for _ in range(n)]
    total = _builtins.len(alphabet) ** _builtins.int(length)
    if total < n:
        raise ValueError("可生成的字符串数量不足")
    result = set()
    while _builtins.len(result) < n:
        result.add(string(length, alphabet))
    return list(result)


def matrix(
    n: int,
    m: int,
    lo: int = 0,
    hi: int = 100,
    *,
    rng: Optional[_random.Random] = None,
) -> Matrix:
    """生成 n 行 m 列的随机整数矩阵。"""
    return Matrix.random(n, m, lo, hi, rng=rng)


def float_matrix(
    n: int,
    m: int,
    lo: float = 0.0,
    hi: float = 1.0,
    *,
    ndigits: Optional[int] = None,
    rng: Optional[_random.Random] = None,
) -> Matrix:
    """生成 n 行 m 列的随机浮点矩阵。"""
    return Matrix.random_float(n, m, lo, hi, ndigits=ndigits, rng=rng)


# ----------------------------------------------------------------------
# 点/边
# ----------------------------------------------------------------------
def point(x1: int, x2: int, y1: int, y2: int) -> Tuple[int, int]:
    """生成矩形区域内的随机整数点。"""
    return (int(x1, x2), int(y1, y2))


def points(
    n: int,
    x1: int,
    x2: int,
    y1: int,
    y2: int,
    *,
    unique: bool = False,
) -> List[Tuple[int, int]]:
    """生成 ``n`` 个矩形区域内的随机整数点。"""
    n = _builtins.int(n)
    if not unique:
        return [point(x1, x2, y1, y2) for _ in range(n)]
    x_lo, x_hi = _builtins.int(x1), _builtins.int(x2)
    y_lo, y_hi = _builtins.int(y1), _builtins.int(y2)
    if x_lo > x_hi:
        x_lo, x_hi = x_hi, x_lo
    if y_lo > y_hi:
        y_lo, y_hi = y_hi, y_lo
    if (x_hi - x_lo + 1) * (y_hi - y_lo + 1) < n:
        raise ValueError("区域内不同点数不足")
    result = set()
    while _builtins.len(result) < n:
        result.add((_random.randint(x_lo, x_hi), _random.randint(y_lo, y_hi)))
    return list(result)


def pairs(
    n: int,
    a_lo: int,
    a_hi: int,
    b_lo: int,
    b_hi: int,
    *,
    unique: bool = False,
) -> List[Tuple[int, int]]:
    """生成 ``n`` 个随机二元组。"""
    n = _builtins.int(n)
    if not unique:
        return [(int(a_lo, a_hi), int(b_lo, b_hi)) for _ in range(n)]
    a_lo, a_hi = _builtins.int(a_lo), _builtins.int(a_hi)
    b_lo, b_hi = _builtins.int(b_lo), _builtins.int(b_hi)
    if a_lo > a_hi:
        a_lo, a_hi = a_hi, a_lo
    if b_lo > b_hi:
        b_lo, b_hi = b_hi, b_lo
    if (a_hi - a_lo + 1) * (b_hi - b_lo + 1) < n:
        raise ValueError("不同二元组数量不足")
    result = set()
    while _builtins.len(result) < n:
        result.add((_random.randint(a_lo, a_hi), _random.randint(b_lo, b_hi)))
    return list(result)


# ----------------------------------------------------------------------
# 结构生成
# ----------------------------------------------------------------------
def graph(n: int, m: int, **kwargs: Any) -> Graph:
    """随机图，参数见 :meth:`ojtool.Graph.random`。"""
    return Graph.random(n, m, **kwargs)


def dag(n: int, m: int, **kwargs: Any) -> Graph:
    """随机 DAG，参数见 :meth:`ojtool.Graph.random_dag`。"""
    return Graph.random_dag(n, m, **kwargs)


def bipartite(n_left: int, n_right: int, m: int, **kwargs: Any) -> Graph:
    """随机二分图，参数见 :meth:`ojtool.Graph.random_bipartite`。"""
    return Graph.random_bipartite(n_left, n_right, m, **kwargs)


def tree(n: int, kind: str = "random", **kwargs: Any) -> Tree:
    """随机树，``kind`` 可选 ``random``/``chain``/``star``/``binary``。"""
    return Tree.random(n, kind, **kwargs)


def binary_tree(n: int, kind: str = "random", **kwargs: Any) -> BinaryTree:
    """随机二叉树。

    ``kind`` 可选：
    - ``"random"``：随机形态；
    - ``"complete"``：完全二叉树；
    - ``"chain"``：单链（可用 ``side="left"/"right"`` 指定方向）。
    """
    if kind == "random":
        return BinaryTree.random(n, **kwargs)
    if kind == "complete":
        return BinaryTree.complete(n, **kwargs)
    if kind == "chain":
        return BinaryTree.chain(n, **kwargs)
    raise ValueError(f"未知的二叉树类型: {kind!r}")


# ----------------------------------------------------------------------
# 质数
# ----------------------------------------------------------------------
def prime(lo: int, hi: int) -> int:
    """随机返回 ``[lo, hi]`` 内的一个质数。"""
    return _random_prime(lo, hi)


def primes(count: int, lo: int, hi: int, *, unique: bool = True) -> List[int]:
    """随机返回 ``count`` 个 ``[lo, hi]`` 内的质数。"""
    return _random_primes(count, lo, hi, unique=unique)


__all__ = [
    "ALPHABET",
    "ALPHABET_LOWERCASE",
    "ALPHABET_UPPERCASE",
    "NUMBERS",
    "seed",
    "int",
    "float",
    "bool",
    "normal",
    "number",
    "choice",
    "choices",
    "shuffle",
    "permutation",
    "ints",
    "int_array",
    "floats",
    "float_array",
    "string",
    "strings",
    "matrix",
    "float_matrix",
    "point",
    "points",
    "pairs",
    "graph",
    "dag",
    "bipartite",
    "tree",
    "binary_tree",
    "prime",
    "primes",
]
