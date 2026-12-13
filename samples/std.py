"""
样例题目标程：最大子段和。

输入：n 和 n 个整数。
输出：最大子段和（子段不能为空）。
"""

import sys


def main():
    data = list(map(int, sys.stdin.buffer.read().split()))
    if not data:
        return
    n = data[0]
    a = data[1 : n + 1]
    best = current = a[0]
    for value in a[1:]:
        current = max(value, current + value)
        best = max(best, current)
    print(best)


if __name__ == "__main__":
    main()
