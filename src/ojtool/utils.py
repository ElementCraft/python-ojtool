"""
兼容旧版的工具函数与常量。

新代码建议直接使用：

- ``ojtool.rand`` 生成随机数；
- ``ojtool.primes_between`` / ``ojtool.is_prime`` 处理质数；
- ``ojtool.Seq`` 生成递推序列。

本模块保留 ``num``、``prime``、``prime_e0_e2`` 等旧名字，方便旧脚本平滑迁移。
"""

from __future__ import annotations

import math
import random
from functools import lru_cache
from typing import List, Tuple

from .prime_utils import is_prime, primes_between, random_prime, random_primes
from .random_utils import ALPHABET, ALPHABET_LOWERCASE, ALPHABET_UPPERCASE, NUMBERS
from .random_utils import int as _random_int
from .structures import Seq


PI = math.pi
E = math.e


def num(a: int, b: int) -> int:
    """生成 ``[a, b]`` 范围内的随机整数（旧接口名）。"""
    return _random_int(a, b)


def prime(a: int, b: int) -> List[int]:
    """返回闭区间 ``[a, b]`` 内的所有质数（旧接口名）。"""
    return primes_between(a, b)


@lru_cache(maxsize=None)
def _sample_primes(lo: int, hi: int, count: int = 64) -> Tuple[int, ...]:
    """在极大区间内抽取部分质数，避免为了兼容旧接口生成上亿个质数。"""
    if hi - lo <= 1_000_000:
        values = primes_between(lo, hi)
        if len(values) <= count:
            return tuple(values)
        step = max(1, len(values) // count)
        return tuple(values[::step][:count])
    rng = random.Random((lo * 1000003 + hi) & 0xFFFFFFFF)
    return tuple(sorted(random_primes(count, lo, hi, rng=rng)))


@lru_cache(maxsize=None)
def prime_e0_e2() -> Tuple[int, ...]:
    """获取 0-99 范围内的所有质数。"""
    return tuple(primes_between(0, 99))


@lru_cache(maxsize=None)
def prime_e2_e3() -> Tuple[int, ...]:
    """获取 100-999 范围内的所有质数。"""
    return tuple(primes_between(100, 999))


@lru_cache(maxsize=None)
def prime_e3_e4() -> Tuple[int, ...]:
    """获取 1000-9999 范围内的所有质数。"""
    return tuple(primes_between(1000, 9999))


@lru_cache(maxsize=None)
def prime_e4_e5() -> Tuple[int, ...]:
    """获取 10000-99999 范围内的所有质数。"""
    return tuple(primes_between(10000, 99999))


@lru_cache(maxsize=None)
def prime_e5_e6() -> Tuple[int, ...]:
    """获取 100000-999999 范围内的所有质数。"""
    return tuple(primes_between(100000, 999999))


@lru_cache(maxsize=None)
def prime_e6_e7() -> Tuple[int, ...]:
    """获取 1000000-9999999 范围内的部分质数（旧接口保留）。"""
    return _sample_primes(1000000, 9999999)


@lru_cache(maxsize=None)
def prime_e7_e8() -> Tuple[int, ...]:
    """获取 10000000-99999999 范围内的部分质数（旧接口保留）。"""
    return _sample_primes(10000000, 99999999)


__all__ = [
    "PI",
    "E",
    "ALPHABET",
    "ALPHABET_LOWERCASE",
    "ALPHABET_UPPERCASE",
    "NUMBERS",
    "num",
    "prime",
    "is_prime",
    "primes_between",
    "random_prime",
    "random_primes",
    "prime_e0_e2",
    "prime_e2_e3",
    "prime_e3_e4",
    "prime_e4_e5",
    "prime_e5_e6",
    "prime_e6_e7",
    "prime_e7_e8",
    "Seq",
]
