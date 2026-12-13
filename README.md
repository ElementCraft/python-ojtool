# ojtool

便利 OnlineJudge 出题人造数据测试点的 Python 工具库。

用少量代码即可生成 `.in` 输入文件，自动运行标程生成 `.out` 输出文件；内置随机数据、序列、矩阵、图、树、二叉树生成工具；支持按子任务组织测试点，并可直接导出 [Hydro](https://hydro.ac) 的 `testdata/config.yaml`。

- Python 3.8+
- 无第三方依赖
- 保留旧版 `IO` API 兼容层

## 目录

- [安装](#安装)
- [快速开始](#快速开始)
- [核心概念](#核心概念)
- [Writer：写输入数据](#writer写输入数据)
- [TestData 参数](#testdata-参数)
- [标程编译与运行](#标程编译与运行)
- [子任务与 Hydro 导出](#子任务与-hydro-导出)
- [随机数据工具 rand](#随机数据工具-rand)
- [数据结构工具](#数据结构工具)
- [质数工具](#质数工具)
- [随机种子与复现](#随机种子与复现)
- [打包、部分生成与清理](#打包部分生成与清理)
- [旧版 IO API](#旧版-io-api)
- [样例与测试](#样例与测试)
- [常见问题](#常见问题)

## 安装

```bash
pip install -e .
```

或直接构建安装包：

```bash
python -m build
pip install dist/ojtool-0.2.0-py3-none-any.whl
```

不安装时也可以设置 `PYTHONPATH` 直接运行：

```bash
PYTHONPATH=src python samples/quickstart.py
```

Windows PowerShell：

```powershell
$env:PYTHONPATH="src"; py -3.11 samples/quickstart.py
```

## 快速开始

题目：给定 `n` 个整数，求最大子段和。

```python
from ojtool import TestData, rand

t = TestData(
    "testdata",
    std="std.cpp",   # 标程：.cpp/.c 自动编译，.py 直接运行
    seed=2025,       # 固定随机种子，数据可复现
)


@t.case(1)
def _(w):
    w.line(5)
    w.line([1, -2, 3, 4, -1])


@t.case(2)
def _(w):
    n = rand.int(1, 20)
    w.line(n)
    w.line(rand.ints(n, -100, 100))


if __name__ == "__main__":
    t.run()
```

运行后会得到：

```text
testdata/
    1.in    1.out
    2.in    2.out
```

`w.line(...)` 写一行，列表会被自动展开为空格分隔的整数。每个数据点函数只负责写 `.in`，`.out` 由标程自动生成。

## 核心概念

### TestData

`TestData` 负责：

1. 保存输出目录、标程、随机种子等配置；
2. 通过 `@t.case(id)` 注册数据点生成函数；
3. 依次生成 `.in`，调用标程生成 `.out`；
4. 可选地写子任务配置、打包 zip。

### 数据点函数

数据点函数接收一个 `Writer`：

```python
@t.case(3)
def _(w):
    n = 10
    w.line(n)
    w.line(rand.ints(n, 1, 100))
```

也可以接收第二个参数 `case`，用于读取数据点 id、随机种子等信息：

```python
@t.case(4)
def _(w, case):
    w.line(case.id)
```

`case` 对象包含：

| 属性 | 说明 |
| --- | --- |
| `case.id` | 数据点 id |
| `case.runtime_seed` | 本数据点本次实际使用的随机种子 |
| `case.seed` | 通过 `@t.case(..., seed=...)` 显式指定的种子，可能为 `None` |
| `case.subtask` | 所属子任务 id |
| `case.name` | 数据点名称 |

### 注册方式

```python
# 显式 id
@t.case(1)
def _(w): ...

# 自动分配 id（从 1 开始，跳过已占用的 id）
@t.case
def _(w): ...

# 带子任务、名称、自定义文件名
@t.case(2, subtask=1, name="小数据", filename="small")
def _(w): ...

# 函数式注册，适合循环批量注册
def make_case(n):
    def generate(w):
        w.line(n)
        w.line(rand.ints(n, 1, 100))
    return generate

for i in range(1, 6):
    t.add_case(i, make_case(10 * i))
```

## Writer：写输入数据

`Writer` 是行导向的，常用方法如下：

| 方法 | 说明 | 示例输出 |
| --- | --- | --- |
| `w.write(*values)` | 追加到当前行，不换行 | `1 2 3` |
| `w.writeln(*values)` | 追加并换行 | `1 2 3\n` |
| `w.line(*values)` | `writeln` 的别名 | `1 2 3\n` |
| `w.lines(rows)` | 每行写一个可迭代对象 | 矩阵、边集 |
| `w.matrix(rows)` | `lines` 的语义别名 | 矩阵 |
| `w.edges(edges)` | `lines` 的语义别名 | `u v` 或 `u v w` |
| `w.raw(text)` | 原样写入文本 | 自定义格式 |
| `w.endl()` | 输出一个换行 | `\n` |

规则：

- `list` / `tuple` 会递归展开，元素之间自动加空格；
- 字符串整体写入，不会被拆成字符；
- 关闭 `Writer` 时，如果最后一行没有换行符，会自动补一个 `\n`；
- 文件统一使用 UTF-8 和 LF 换行，Windows 下也会生成 `\n`。

示例：

```python
@t.case(1)
def _(w):
    w.writeln(3, 4)             # 3 4
    w.line([1, 2, 3])           # 1 2 3
    w.line([[1, 2], [3, 4]])    # 1 2 3 4（递归展开）
    w.lines([[1, 2], [3, 4]])   # 1 2
                                # 3 4
    w.write("A")
    w.writeln("B")              # A B
    w.raw("raw text\n")         # 原样输出
```

## TestData 参数

| 参数 | 默认值 | 说明 |
| --- | --- | --- |
| `out_dir` | `"testdata"` | 输出目录，Hydro 题目一般就叫 `testdata` |
| `std` | `None` | 标程路径；`None` 表示只生成 `.in` |
| `prefix` | `""` | 平铺模式文件名前缀，如 `prefix="data"` 得到 `data1.in` |
| `in_suffix` | `".in"` | 输入后缀 |
| `out_suffix` | `".out"` | 输出后缀，也可设为 `".ans"` |
| `seed` | `None` | 随机种子；不传时自动生成并打印 |
| `timeout` | `10.0` | 单个数据点运行标程的超时秒数；`None` 表示不限制 |
| `verbose` | `True` | 是否打印进度 |
| `strict` | `True` | 标程失败时是否抛异常；`False` 时警告并继续 |
| `format` | `"flat"` | `"flat"` 通用平铺；`"hydro"` 生成 Hydro `config.yaml` |
| `compile` | `True` | 是否自动编译 C/C++ 标程 |
| `cwd` | `None` | 编译/运行标程的工作目录，默认当前目录 |
| `compile_args` | `None` | 追加编译参数，如 `["-DONLINE_JUDGE"]` |
| `cxx` / `cc` | `None` | 指定 C++ / C 编译器 |
| `time_limit` | `None` | Hydro 全局时间限制，数字表示秒，也可传 `"1s"` |
| `memory_limit` | `None` | Hydro 全局内存限制，数字表示 MB，也可传 `"256m"` |
| `hydro_config` | `None` | 额外写入 Hydro `config.yaml` 的全局字段 |

## 标程编译与运行

`std` 支持：

| 类型 | 行为 |
| --- | --- |
| `.cpp` / `.cc` / `.cxx` | 自动用 g++/clang++ 编译，源文件更新时重新编译 |
| `.c` | 自动用 gcc/clang 编译 |
| `.py` | 用当前 Python 解释器运行 |
| 已编译程序 / `.exe` | 直接运行 |
| `None` | 只生成 `.in`，不生成 `.out` |

编译缓存：编译产物放在源文件旁边，例如 `std.cpp -> std.exe`（Windows）或 `std.cpp -> std`（Linux/macOS）。源文件没有变化时不会重复编译。

编译器查找顺序：

1. 构造参数 `cxx` / `cc`
2. 环境变量 `CXX` / `CC`（支持 `CXX="ccache g++"`）
3. `g++` / `clang++` / `c++`，或 `gcc` / `clang` / `cc`

运行方式：

- 使用文件重定向，不经过 shell，路径带空格也没问题；
- 库以二进制模式打开输入/输出文件，`.in` 固定使用 LF 换行，不受 Windows 文本模式影响；
- 标程返回非零退出码、超时都会报错；
- 失败时删除不完整的 `.out`，但保留完整的 `.in` 方便排查；
- 空输出文件会给出警告。

## 子任务与 Hydro 导出

### 通用平铺模式

默认 `format="flat"`。注册子任务后，除 `.in/.out` 外会额外写出 `subtasks.json`：

```python
t = TestData("testdata", std="std.cpp")

t.subtask(1, score=30, name="small")
t.subtask(2, score=70, name="large")

@t.case(1, subtask=1)
def _(w): ...

@t.case(2, subtask=2)
def _(w): ...
```

`subtasks.json` 记录每个子任务的数据点、分值和文件映射，适合自行处理或转成其它 OJ 格式。

### Hydro 模式

Hydro 的测试数据格式是在 `testdata/config.yaml` 中用 `subtasks` 描述子任务。使用 `format="hydro"` 可直接生成：

```python
from pathlib import Path
from ojtool import TestData, rand

t = TestData(
    "testdata",
    std="std.cpp",
    seed=2025,
    format="hydro",
    time_limit=1,       # 全局 1s
    memory_limit=256,   # 全局 256MB
)

t.subtask(1, score=20, name="n <= 10")
t.subtask(2, score=30, name="n <= 1000", depends=[1])
t.subtask(3, score=50, name="n <= 100000", depends=[2])


@t.case(1, subtask=1)
def _(w):
    n = rand.int(1, 10)
    w.line(n)
    w.line(rand.ints(n, -100, 100))


@t.case(2, subtask=2)
def _(w):
    n = rand.int(100, 1000)
    w.line(n)
    w.line(rand.ints(n, -10**6, 10**6))

# ...

t.run(zip=True)
```

生成目录：

```text
testdata/
    config.yaml
    data1-1.in    data1-1.out
    data1-2.in    data1-2.out
    data2-1.in    data2-1.out
    ...
    data.zip
```

`config.yaml` 示例：

```yaml
time: "1s"
memory: "256m"
subtasks:
  - id: 1
    score: 20
    type: min
    cases:
      - input: data1-1.in
        output: data1-1.out
  - id: 2
    score: 30
    type: min
    if: [1]
    cases:
      - input: data2-1.in
        output: data2-1.out
  - id: 3
    score: 50
    type: min
    if: [2]
    cases:
      - input: data3-1.in
        output: data3-1.out
```

要点：

- `subtask(id, score=..., type=..., time=..., memory=..., depends=...)` 对应 Hydro 的子任务字段；
- `depends=[1]` 会写成 `if: [1]`；
- `type` 支持 `min` / `max` / `sum`，默认 `min`；
- Hydro 子任务模式需要 `std` 生成 `.out`，只生成输入文件请使用 `format="flat"`；
- Hydro 模式要求每个子任务都设置 `score`，所有数据点都必须属于某个子任务；
- 每个子任务内文件自动命名为 `data<子任务id>-<序号>.in/.out`，此时 `prefix` 不参与命名；
- 子任务总分不是 100 时会给出警告；
- `hydro_config` 可写入其它全局字段，例如：

```python
TestData(
    "testdata",
    std="std.cpp",
    format="hydro",
    hydro_config={
        "checker_type": "testlib",
        "langs": ["cpp", "python"],
    },
)
```

### Hydro 文件识别

- 没有 `config.yaml` 的 `cases` / `subtasks` 时，Hydro 会自动识别“字母前缀 + 数字”的文件名，例如 `1.in`、`data1.in`、`a1.in`；
- 带连字符的 `data1-1.in` 不会被自动识别，但本库会在 `config.yaml` 的 `cases` 中显式列出，因此可以正常使用；
- 平铺模式使用自定义前缀（如 `test_`）导致文件名不符合自动识别规则时，本库会打印警告。

把 `testdata` 目录或生成的 `data.zip` 上传到 Hydro 的题目测试数据即可。`data.zip` 内是 `testdata` 目录下的文件（`config.yaml` 在根部），不包含题面和 `problem.yaml`；题面、时间限制等仍在 Hydro 的题目设置中填写。Hydro 官方格式说明见 [测试数据格式](https://docs.hydro.ac/zh/docs/Hydro/user/testdata) 和 [常见题型制作心得](https://docs.hydro.ac/zh/docs/Hydro/user/problem-create)。

## 随机数据工具 rand

`rand` 使用标准库 `random`，`TestData` 会在每个数据点开始前重新播种。

### 基础随机数

```python
from ojtool import rand

rand.int(1, 100)                 # [1, 100] 随机整数
rand.float(0, 1, ndigits=3)      # 保留 3 位小数
rand.bool(0.3)                   # 30% 概率 True
rand.normal(0, 1)                # 正态分布
rand.number(5)                   # 恰好 5 位的整数
rand.choice(["A", "B", "C"])
rand.choices([1, 2, 3], k=5, weights=[1, 1, 10])
rand.shuffle([1, 2, 3])          # 打乱后的列表
rand.permutation(10)             # 1..10 的随机排列
```

### 数组与字符串

```python
rand.ints(10, 1, 100)                       # 10 个随机整数
rand.ints(10, 1, 100, unique=True)          # 互不相同
rand.ints(10, 1, 100, sorted=True)          # 升序
rand.ints(10, 1, 100, sorted=True, reverse=True)  # 降序
rand.floats(10, 0, 1, ndigits=2)
rand.string(20)                              # 小写字母串
rand.string(20, alphabet="01")               # 01 串
rand.strings(10, 5, unique=True)
```

### 矩阵、点、边

```python
m = rand.matrix(3, 4, -100, 100)     # Matrix 对象
w.line(m.n, m.m)
w.lines(m)

p = rand.point(1, 100, 1, 100)       # (x, y)
ps = rand.points(10, 1, 100, 1, 100, unique=True)
pairs = rand.pairs(10, 1, 100, 1, 100, unique=True)
```

### 图、树、二叉树

```python
g = rand.graph(10, 20, connected=True)
w.line(g.n, len(g.edges))
w.lines(g.edges)

g = rand.graph(10, 20, directed=True, connected=True)
g = rand.graph(10, 20, weighted=True, weight_range=(1, 100))

dag = rand.dag(10, 20, connected=True)
bip = rand.bipartite(5, 5, 10)

tree = rand.tree(10, "random")   # random / chain / star / binary
bt = rand.binary_tree(10, "complete")  # random / complete / chain
```

### 质数

```python
rand.prime(1000, 10000)          # 随机一个质数
rand.primes(10, 1000, 10000)     # 10 个不同质数
```

## 数据结构工具

### Seq

带记忆化的序列，适合递推：

```python
from ojtool import Seq

fib = Seq(lambda i, get: get(i - 1) + get(i - 2), [0, 1])
fib.get(10)          # 55
fib.getrange(0, 5)   # [0, 1, 1, 2, 3, 5]
fib.take(5)          # [0, 1, 1, 2, 3]

Seq.arithmetic(2, 3).take(4)   # [2, 5, 8, 11]
Seq.geometric(1, 2).take(4)    # [1, 2, 4, 8]
Seq.fibonacci(1, 1).get(10)    # 89
```

也支持一元函数：

```python
Seq(lambda i: i * i).getrange(0, 5)
```

### Matrix

```python
from ojtool import Matrix

Matrix.random(3, 4, 1, 100)
Matrix.filled(3, 4, 0)
Matrix.identity(3)
Matrix.symmetric(3, 1, 100)
Matrix.from_function(3, 3, lambda i, j: i * j)

m.transpose()
m.flatten()
```

### Graph

节点编号默认从 1 开始：

```python
from ojtool import Graph

g = Graph(5)
g.add_edge(1, 2)
g.add_edge(2, 3)
w.line(g.n, len(g.edges))
w.lines(g.edges)                 # 1 2 / 2 3
w.lines(g.adjacency())           # n 行邻接表
w.lines(g.adjacency(pad=True))   # 按节点编号补前置空位，可直接 adj[v]

g.connected
g.is_tree
g.degree(1)
g.neighbors(1)
```

`Graph.random(...)` / `Graph.random_dag(...)` / `Graph.random_bipartite(...)` 的参数见上一节。

### Tree

```python
from ojtool import Tree

tree = Tree.random(10, "random")
tree = Tree.chain(10)
tree = Tree.star(10)
tree = Tree.binary(10)
tree = Tree.from_parents([1, 1, 2, 3])

tree.parent_array()   # 下标与节点编号对齐，根的父亲为 0
tree.depths()
tree.height()
tree.preorder()
tree.postorder()
tree.level_order()
```

常见“给出 `p_2 ... p_n`”的输入格式：

```python
tree = Tree.random(n)
w.line(n)
w.line(tree.parent_array()[2:])
```

### BinaryTree

```python
from ojtool import BinaryTree

bt = BinaryTree.complete(10)
bt = BinaryTree.random(10)
bt = BinaryTree.chain(10, side="left")

bt.left_array()     # 1-based，下标 0 占位，空孩子为 0
bt.right_array()
bt.parent_array()
bt.preorder()
bt.inorder()
bt.postorder()
bt.level_order()
bt.height()
```

输出“每个节点左右孩子”的格式：

```python
left, right = bt.left_array(), bt.right_array()
for node in range(1, bt.n + 1):
    w.line(left[node], right[node])
```

## 质数工具

```python
from ojtool import is_prime, primes, random_prime, random_primes

is_prime(97)                 # True
primes(10, 30)               # [11, 13, 17, 19, 23, 29]
primes(30, 10)               # 自动交换大小
random_prime(1000, 2000)
random_primes(10, 1000, 2000, unique=True)
```

- `is_prime`：64 位整数范围内的确定性 Miller-Rabin；
- `primes`：小范围埃氏筛，大范围分段筛；
- 旧接口 `prime(a, b)`、`prime_e0_e2()` 等仍保留在 `ojtool.utils` 和顶层。

## 随机种子与复现

```python
t = TestData("testdata", std="std.cpp", seed=2025)
```

- 每个数据点开始前，库会以 `(seed, case.id)` 派生出独立种子并调用 `random.seed(...)`；
- 数据点内部使用 `rand.*` 或标准库 `random` 都能得到可复现的数据；
- 不传 `seed` 时会生成一个随机种子并打印，运行结束后可通过 `t.seed` 查看；
- 单独为某个数据点指定种子：`@t.case(1, seed=123)`。

## 打包、部分生成与清理

```python
t.run(zip=True)                    # 打包到 testdata/data.zip
t.run(zip=True, zip_name="x.zip")  # 自定义 zip 名
t.pack("x.zip")                    # 单独打包

t.run(only=2)                      # 只生成数据点 2（便于调试）
t.run(only=[1, 3, 5])

t.clean()                          # 删除本对象上一次生成的 .in/.out/配置/zip
t.run(clean=True)                  # 生成前先清理上一次的产物
```

`t.run()` 返回 `CaseResult` 列表，包含数据点对象、实际种子、输入/输出路径、耗时和错误信息。

注意：`only` 模式只生成选中的数据点，不会更新 `config.yaml` / `subtasks.json`，避免把不完整的数据配置写进文件。

## 旧版 IO API

旧脚本可以不改：

```python
from ojtool import IO

io = IO(2, std="std.cpp", save_path="tmp/")


class Task:
    def data_1(self, case_id):
        io.writeln(5)
        io.writeln([1, 2, 3, 4, 5])

    def default(self, case_id):
        io.writeln(3)
        io.writeln([case_id, case_id + 1, case_id + 2])


io.done(Task(), zip=True)
```

兼容说明：

- `data_1 ... data_n` 与 `default` 的查找规则保持不变；
- `write` / `writeln` 的语义保持不变；
- 旧版只打印标程错误并继续，兼容层使用 `strict=False`；
- `IN` / `OUT` 属性仍存在，但不再填充；
- `std` 支持 `.cpp` 自动编译是新增能力；
- 旧的 `num`、`prime`、`prime_e0_e2`、`Seq` 等仍可从 `ojtool.utils` 导入。

迁移到新 API：

| 旧写法 | 新写法 |
| --- | --- |
| `io = IO(n, std=...)` | `t = TestData("testdata", std=...)` |
| `class T: def data_1(self, i)` | `@t.case(1) def _(w)` |
| `io.writeln(...)` | `w.writeln(...)` / `w.line(...)` |
| `io.done(T())` | `t.run()` |
| `from ojtool.utils import *` | `from ojtool import rand, Seq, primes` |

## 样例与测试

样例都在 `samples/`：

| 文件 | 内容 |
| --- | --- |
| `samples/quickstart.py` | 新 API 快速开始，自动编译 C++ 标程 |
| `samples/hydro_subtasks.py` | Hydro 子任务、依赖、打包 |
| `samples/structures.py` | 矩阵、图、树、二叉树、数列 |
| `samples/samples.py` | 旧版 IO API 兼容示例 |
| `samples/std.py` / `std.cpp` | 最大子段和标程 |
| `samples/token_std.py` | 通用统计型标程 |

运行：

```bash
PYTHONPATH=src python samples/quickstart.py
PYTHONPATH=src python samples/hydro_subtasks.py
PYTHONPATH=src python samples/structures.py
PYTHONPATH=src python samples/samples.py
```

单元测试（标准库 `unittest`，无需 pytest）：

```bash
python run_tests.py
```

或：

```bash
PYTHONPATH=src python -m unittest discover -s tests -v
```

## 常见问题

**Q：Windows 上提示找不到 g++？**

安装 MinGW-w64，确保 `g++` 在 `PATH` 中；或设置 `CXX=C:/mingw64/bin/g++.exe`；或者直接传入已编译的 `std.exe`。

**Q：Hydro 提示无法解析测试数据？**

- 使用 `format="hydro"` 时会生成 `config.yaml`，确认它和 `.in/.out` 在同一目录；
- 平铺模式不生成 `config.yaml` 时，文件名必须符合“字母前缀 + 数字”，如 `1.in`、`data1.in`；
- 子任务模式推荐使用默认的 `data<id>-<序号>.in` 命名，由 `config.yaml` 显式引用。

**Q：标程路径相对于哪里？**

相对于当前工作目录（可用 `cwd=` 修改）。建议在题目目录里运行生成脚本，或用 `Path(__file__).resolve().parent` 拼绝对路径，样例即采用这种方式。

**Q：输出文件为空？**

库会打印警告。请检查标程是否从标准输入读取、是否正常输出、是否因异常提前退出。

**Q：能否只生成 `.in`？**

`TestData(..., std=None)` 即可，此时不会调用标程，也不会生成 `.out`。

**Q：数据能复现吗？**

固定 `seed` 即可。数据点按 id 派生种子，与注册顺序无关，因此调整代码顺序后仍能复现同一个数据点的随机数据。
