// 样例题目标程：最大子段和。
// 输入：n 和 n 个整数。
// 输出：最大子段和（子段不能为空）。
#include <algorithm>
#include <iostream>
#include <limits>

int main() {
    std::ios::sync_with_stdio(false);
    std::cin.tie(nullptr);

    int n;
    if (!(std::cin >> n)) {
        return 0;
    }
    long long best = std::numeric_limits<long long>::min();
    long long current = 0;
    for (int i = 0; i < n; ++i) {
        long long value;
        std::cin >> value;
        current = std::max(value, current + value);
        best = std::max(best, current);
    }
    std::cout << best << '\n';
    return 0;
}
