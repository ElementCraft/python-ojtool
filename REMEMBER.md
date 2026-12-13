# 项目记忆

## 2026-12-14 重构（v0.2.0）

用户希望重构整个工具库，使用法更简便、功能更全。已确认的方向：

- **保留旧版 `IO` 兼容层**：旧脚本不用改；新代码主推 `TestData`。
- **主 API：装饰器 + TestData**：`t = TestData(...); @t.case(1) def _(w): ...; t.run()`。
- **标程自动编译**：`.cpp/.c` 用 g++/gcc/clang 自动编译（按 mtime 缓存），`.py` 直接运行，也支持已编译程序。
- **子任务配合 Hydro**：已实现 `format="hydro"`，生成 Hydro 的 `testdata/config.yaml`。

## Hydro 子任务格式（重要）

来源：
- https://docs.hydro.ac/zh/docs/Hydro/user/testdata
- https://docs.hydro.ac/zh/docs/Hydro/user/problem-create

Hydro 在 `testdata/config.yaml` 中用 `subtasks` 描述子任务（`cases` 是已废弃字段）：

```yaml
time: "1s"
memory: "256m"
subtasks:
  - id: 1
    score: 30
    type: min          # min/max/sum
    if: [0]            # 依赖的子任务 id
    cases:
      - input: data1-1.in
        output: data1-1.out
```

约定与注意事项：

- 子任务文件推荐命名 `data<子任务id>-<序号>.in/.out`；本库 Hydro 模式自动使用该命名。
- 无 `config.yaml` 时 Hydro 自动识别“字母前缀 + 数字”的文件名（`1.in`、`data1.in`）。
- `data1-1.in` 带连字符，不会被自动识别，必须由 `config.yaml` 的 `cases` 显式列出；本库会生成。
- 子任务 `if` 依赖使用子任务 id，不是数组下标，本库 `depends=[1]` 对应子任务 id 1。
- `type` 默认 `min`；`time` 数字按秒，`memory` 数字按 MB，字符串则原样写入。
- 本库 Hydro 模式要求所有数据点都属于子任务，且每个子任务设置 `score`；总分不为 100 会警告。
- `hydro_config` 可追加 `checker_type`、`filename`、`langs` 等全局字段。

## 环境注意事项

- 默认 `python` 指向 `D:/SDK/mingw/mingw64/bin/python.exe`（Python 3.9.13）；`pip` 属于 Python 3.11。测试用 **`py -3.11 run_tests.py`**。
- `pytest` 未安装。测试统一使用标准库 `unittest`，入口 `run_tests.py`。
- `g++ 12.1.0`（MSYS2 MinGW）可用，自动编译测试与 `samples/quickstart.py` 已验证。
- WebFetch 无法访问 `docs.hydro.ac`、`raw.githubusercontent.com`（网络/安全策略）；Hydro 格式通过 WebSearch 摘要确认。
- 目标 Python 版本 `>=3.8`，代码避免 3.9+ 专属语法；构建用 setuptools。

## 代码结构

```
src/ojtool/
  core.py         TestData / Case / Subtask / BuildError
  writer.py       Writer（行导向输入写入器）
  runner.py       StdProgram：编译、运行、超时、重定向
  random_utils.py rand 随机工具
  structures.py   Seq / Matrix / Graph / Tree / BinaryTree
  prime_utils.py  Miller-Rabin、埃氏筛、分段筛、随机质数
  hydro.py        Hydro config.yaml 生成（自带精简 YAML 输出器）
  legacy.py       旧版 IO 兼容层
  utils.py        旧版 num/prime/prime_e*/Seq 兼容
  ojtool.py       from ojtool.ojtool import IO 兼容
```

设计要点：

- 图节点默认 1-based，`base=0` 可切换；`Graph.edges` 保持插入顺序。
- `Graph.random(connected=True)` 无向图先造生成树；有向图保证根节点可达所有点。
- `BinaryTree` 内部用 `-1` 表示空，避免与节点 0 混淆；`left_array()` 等对外空孩子为 0。
- 每个数据点开始前 `random.seed((seed, case.id) 派生)`, 与注册顺序无关；数据可复现。
- `std` 失败时保留完整 `.in` 并删除不完整 `.out`；`strict=False` 时继续并记录 `CaseResult.error`。
- 库写出的 `.in`、配置和元数据统一 UTF-8 + LF；标程输出的 `.out` 换行由标程决定。
- 所有生成文件相对路径默认相对当前工作目录；样例用 `Path(__file__).parent` 拼绝对路径。
- `.gitignore` 忽略 `samples/testdata/`、`*.exe`、`samples/tmp/`；样例产物不入库。

## 测试与样例

- 单元测试：58 个，`py -3.11 run_tests.py` 全部通过（2026-12-14）；Python 3.9/3.12 下也通过。
- 样例：`samples/quickstart.py`、`hydro_subtasks.py`、`structures.py`、`samples.py`，均已实际运行通过。
- 已生成过的样例产物：`samples/testdata/`、`samples/tmp/`、`samples/std.exe`，均被 gitignore。

## 已知限制

- Java 标程不自动编译（会给出明确提示）；可用 C++/Python 或手动编译。
- 标程统一按标准输入/输出运行；Hydro `filename` 文件 IO 只写入 config.yaml，不改变标程运行方式。
- Hydro `type=sum` 的逐测试点分值可通过 `@t.case(..., score=...)` 写入，但普通模式不校验分值语义。
- `run(only=...)` 只生成选中数据点，不更新 `config.yaml` / `subtasks.json`。
- 并行生成未实现（随机源是全局 `random`，串行保证可复现）。
