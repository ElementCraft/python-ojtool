"""通用样例标程：读取所有整数，输出整数个数和总和。"""

import sys


def main():
    values = list(map(int, sys.stdin.buffer.read().split()))
    print(len(values), sum(values))


if __name__ == "__main__":
    main()
