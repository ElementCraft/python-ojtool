"""
ojtool —— Online Judge 测试数据生成工具。

快速开始::

    from ojtool import TestData, rand

    t = TestData("testdata", std="std.cpp", seed=2025)

    @t.case(1)
    def _(w):
        n = rand.int(1, 10)
        w.line(n)
        w.line(rand.ints(n, 1, 100))

    t.run()
"""

from .core import BuildError, Case, CaseResult, Generator, Subtask, TestData
from .legacy import IO
from .prime_utils import is_prime, primes_between, random_prime, random_primes
from .runner import RunResult, StdProgram, StdProgramError
from .structures import BinaryTree, Graph, Matrix, Seq, Tree
from .utils import (
    ALPHABET,
    ALPHABET_LOWERCASE,
    ALPHABET_UPPERCASE,
    E,
    NUMBERS,
    PI,
    num,
    prime_e0_e2,
    prime_e2_e3,
    prime_e3_e4,
    prime_e4_e5,
    prime_e5_e6,
    prime_e6_e7,
    prime_e7_e8,
)
from .writer import Writer
from . import random_utils as rand


__version__ = "0.2.0"

# 常用别名：primes(lo, hi) 列出区间内所有质数，prime(lo, hi) 同义。
primes = primes_between
prime = primes_between

__all__ = [
    "__version__",
    # 核心
    "TestData",
    "Generator",
    "Writer",
    "IO",
    "Case",
    "Subtask",
    "CaseResult",
    "BuildError",
    "StdProgram",
    "StdProgramError",
    "RunResult",
    # 随机工具
    "rand",
    # 数据结构
    "Seq",
    "Matrix",
    "Graph",
    "Tree",
    "BinaryTree",
    # 质数
    "primes",
    "prime",
    "primes_between",
    "is_prime",
    "random_prime",
    "random_primes",
    # 旧版常量/函数
    "PI",
    "E",
    "ALPHABET",
    "ALPHABET_LOWERCASE",
    "ALPHABET_UPPERCASE",
    "NUMBERS",
    "num",
    "prime_e0_e2",
    "prime_e2_e3",
    "prime_e3_e4",
    "prime_e4_e5",
    "prime_e5_e6",
    "prime_e6_e7",
    "prime_e7_e8",
]
