"""
质数工具。

旧版库把几组质数硬编码在 ``data.py`` 中，覆盖范围有限且体积较大。
新版改为按需计算：

- ``is_prime``：64 位整数范围内的确定性 Miller-Rabin；
- ``primes_between``：小范围埃氏筛，大范围分段筛；
- ``random_prime`` / ``random_primes``：按需采样质数，适合造数据时随机取质数。
"""

from __future__ import annotations

import math
import random
from typing import List, Optional

# 前 12 个质数作为 Miller-Rabin 的底数，可确定判断 64 位整数。
_MR_BASES = (2, 3, 5, 7, 11, 13, 17, 19, 23, 29, 31, 37)


def is_prime(n: int) -> bool:
    """判断 ``n`` 是否为质数（支持 64 位整数）。"""
    try:
        n = int(n)
    except (TypeError, ValueError):
        return False
    if n < 2:
        return False
    for p in _MR_BASES:
        if n % p == 0:
            return n == p

    # 把 n - 1 写成 d * 2^s
    d = n - 1
    s = 0
    while d % 2 == 0:
        d //= 2
        s += 1
    for a in _MR_BASES:
        if a >= n:
            continue
        x = pow(a, d, n)
        if x == 1 or x == n - 1:
            continue
        for _ in range(s - 1):
            x = (x * x) % n
            if x == n - 1:
                break
        else:
            return False
    return True


def _simple_sieve(limit: int) -> List[int]:
    """返回 [2, limit] 内的所有质数。"""
    if limit < 2:
        return []
    sieve = bytearray(b"\x01") * (limit + 1)
    sieve[0:2] = b"\x00\x00"
    for i in range(2, math.isqrt(limit) + 1):
        if sieve[i]:
            start = i * i
            sieve[start::i] = b"\x00" * (((limit - start) // i) + 1)
    return [i for i in range(2, limit + 1) if sieve[i]]


# 小范围直接整体筛，超过该值时使用分段筛，避免一次性分配过大内存。
_SIMPLE_SIEVE_LIMIT = 10_000_000
_SEGMENT_SIZE = 1_000_000


def primes_between(lo: int, hi: int) -> List[int]:
    """返回闭区间 ``[lo, hi]`` 内的所有质数。

    参数会自动转成整数，并自动交换大小关系，使用更省心。
    """
    lo, hi = int(lo), int(hi)
    if lo > hi:
        lo, hi = hi, lo
    if hi < 2:
        return []
    lo = max(lo, 2)
    if hi <= _SIMPLE_SIEVE_LIMIT:
        return [p for p in _simple_sieve(hi) if p >= lo]

    # 分段筛：先用 sqrt(hi) 内的质数作为筛子，再逐段标记。
    base_primes = _simple_sieve(math.isqrt(hi))
    result: List[int] = []
    for start in range(lo, hi + 1, _SEGMENT_SIZE):
        end = min(start + _SEGMENT_SIZE - 1, hi)
        mark = bytearray(b"\x01") * (end - start + 1)
        for p in base_primes:
            if p * p > end:
                break
            first = max(p * p, ((start + p - 1) // p) * p)
            for value in range(first, end + 1, p):
                mark[value - start] = 0
        result.extend(start + i for i, ok in enumerate(mark) if ok)
    return result


def iter_primes(lo: int, hi: int):
    """惰性迭代 ``[lo, hi]`` 内的质数。"""
    for p in primes_between(lo, hi):
        yield p


def random_prime(lo: int, hi: int, *, rng: Optional[random.Random] = None) -> int:
    """随机返回 ``[lo, hi]`` 内的一个质数。

    当区间内不存在质数时抛出 ``ValueError``。
    """
    lo, hi = int(lo), int(hi)
    if lo > hi:
        lo, hi = hi, lo
    if hi < 2:
        raise ValueError(f"[{lo}, {hi}] 内没有质数")

    generator = rng or random
    lo = max(lo, 2)
    # 小区间直接列出所有质数，保证一定能取到。
    if hi - lo <= 200_000:
        candidates = primes_between(lo, hi)
        if not candidates:
            raise ValueError(f"[{lo}, {hi}] 内没有质数")
        return generator.choice(candidates)

    # 大区间用 Miller-Rabin 随机探测，避免生成整个质数表。
    for _ in range(20_000):
        candidate = generator.randint(lo, hi)
        if is_prime(candidate):
            return candidate
    # 极端情况下（例如区间内只有极少质数）退化为分段搜索。
    for p in primes_between(lo, min(hi, lo + 20_000_000)):
        return p
    raise ValueError(f"[{lo}, {hi}] 内没有找到质数")


def random_primes(
    count: int,
    lo: int,
    hi: int,
    *,
    unique: bool = True,
    rng: Optional[random.Random] = None,
) -> List[int]:
    """随机返回 ``count`` 个 ``[lo, hi]`` 内的质数。

    ``unique=True``（默认）时保证互不相同。
    """
    count = int(count)
    if count <= 0:
        return []
    lo, hi = int(lo), int(hi)
    if lo > hi:
        lo, hi = hi, lo
    generator = rng or random

    if hi - lo <= 2_000_000:
        all_primes = primes_between(lo, hi)
        if len(all_primes) < count:
            raise ValueError(
                f"[{lo}, {hi}] 内只有 {len(all_primes)} 个质数，无法生成 {count} 个"
            )
        if unique:
            return generator.sample(all_primes, count)
        return generator.choices(all_primes, k=count)

    result: List[int] = []
    seen = set()
    attempts = 0
    max_attempts = max(10_000, count * 200)
    while len(result) < count and attempts < max_attempts:
        attempts += 1
        p = random_prime(lo, hi, rng=generator)
        if not unique or p not in seen:
            seen.add(p)
            result.append(p)
    if len(result) < count:
        raise ValueError(f"在 [{lo}, {hi}] 内未能生成 {count} 个不同质数")
    return result
