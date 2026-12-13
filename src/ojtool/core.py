"""
新版本核心：``TestData``。

一个最小的数据生成脚本::

    from ojtool import TestData, rand

    t = TestData("testdata", std="std.cpp", seed=2025)

    @t.case(1)
    def _(w):
        n = rand.int(1, 10)
        w.line(n)
        w.line(rand.ints(n, 1, 100))

    t.run()

支持：
- 装饰器注册数据点，自动生成 .in 并调用标程生成 .out；
- 按子任务组织测试点；
- 按 Hydro OJ 的 ``testdata/config.yaml`` 格式导出子任务；
- 固定随机种子，复现数据；
- 仅生成部分数据点、打包 zip。
"""

from __future__ import annotations

import inspect
import json
import os
import random
import secrets
import sys
import time
import zipfile
import zlib
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Callable, Dict, Iterable, List, Optional, Sequence, Tuple, Union

from .hydro import build_hydro_config, is_hydro_auto_name
from .runner import StdProgram
from .writer import Writer


CaseId = Union[int, str]
_BAD_FILENAME_CHARS = set('<>:"/\\|?*\x00')


class BuildError(RuntimeError):
    """数据点生成失败。"""


@dataclass
class Subtask:
    """一个子任务。

    属性:
        id: 子任务编号，Hydro 的 ``id`` 字段；也是文件命名 ``data<id>-<n>`` 中的 id。
        score: 分值，Hydro 模式必填。
        name: 便于阅读的名称，仅写入通用 subtasks.json。
        type: Hydro 计分方式，``min``/``max``/``sum``，默认 ``min``。
        time: 子任务时间限制，数字表示秒，也可传 ``"1s"``。
        memory: 子任务内存限制，数字表示 MB，也可传 ``"256m"``。
        depends: 依赖的子任务 id 列表，对应 Hydro 的 ``if`` 字段。
        order: 注册顺序，内部使用。
    """

    id: int
    score: Optional[float] = None
    name: Optional[str] = None
    type: str = "min"
    time: Optional[Union[int, float, str]] = None
    memory: Optional[Union[int, float, str]] = None
    depends: Tuple[int, ...] = ()
    order: int = 0


@dataclass
class Case:
    """一个测试点。"""

    id: CaseId
    func: Callable[..., Any]
    subtask: Optional[int] = None
    name: Optional[str] = None
    filename: Optional[str] = None
    score: Optional[float] = None
    seed: Optional[int] = None
    runtime_seed: Optional[int] = None
    order: int = 0


@dataclass
class CaseResult:
    """单个测试点的生成结果。"""

    case: Case
    seed: int
    input_path: Optional[Path]
    output_path: Optional[Path]
    elapsed: float
    error: Optional[str] = None


def _validate_stem(stem: str, what: str) -> None:
    if not stem:
        raise ValueError(f"{what}不能为空")
    if stem in (".", ".."):
        raise ValueError(f"{what}不能是 '.' 或 '..'")
    if stem.endswith(" ") or stem.endswith("."):
        raise ValueError(f"{what}不能以空格或点结尾: {stem!r}")
    bad = _BAD_FILENAME_CHARS.intersection(stem)
    if bad:
        raise ValueError(f"{what}包含非法字符: {''.join(sorted(bad))!r}")


def _normalize_suffix(suffix: str) -> str:
    suffix = str(suffix)
    if not suffix:
        raise ValueError("文件后缀不能为空")
    if not suffix.startswith("."):
        suffix = "." + suffix
    if len(suffix) < 2:
        raise ValueError(f"文件后缀不合法: {suffix!r}")
    if any(char in suffix for char in "/\\"):
        raise ValueError(f"文件后缀不能包含路径分隔符: {suffix!r}")
    return suffix


def _stable_code(value: Any) -> int:
    """把 int/str/其它对象稳定映射到 32 位整数。"""
    if isinstance(value, int) and not isinstance(value, bool):
        return value & 0xFFFFFFFF
    return zlib.crc32(str(value).encode("utf-8")) & 0xFFFFFFFF


def _case_seed(seed: int, case: Case) -> int:
    if case.seed is not None:
        return _stable_code(case.seed)
    return (seed * 1000003 + _stable_code(case.id)) & 0xFFFFFFFF


def _call_case(func: Callable[..., Any], writer: Writer, case: Case) -> Any:
    """根据函数签名决定传 ``w`` 还是 ``(w, case)``。"""
    try:
        parameters = list(inspect.signature(func).parameters.values())
    except (TypeError, ValueError):
        return func(writer)
    positional = 0
    keyword_case = False
    for parameter in parameters:
        if parameter.kind == inspect.Parameter.VAR_POSITIONAL:
            return func(writer, case)
        if parameter.kind in (
            inspect.Parameter.POSITIONAL_ONLY,
            inspect.Parameter.POSITIONAL_OR_KEYWORD,
        ):
            positional += 1
        elif parameter.kind == inspect.Parameter.KEYWORD_ONLY and parameter.name == "case":
            keyword_case = True
    if positional >= 2:
        return func(writer, case)
    if keyword_case:
        return func(writer, case=case)
    return func(writer)


class TestData:
    """OJ 测试数据生成器。

    参数:
        out_dir: 输出目录，默认 ``testdata``（Hydro 题目目录的常见名字）。
        std: 标程路径。可以是 ``.cpp``/``.c``（自动编译）、``.py`` 或已编译程序；
            传 ``None`` 时只生成 ``.in``。
        prefix: 平铺模式下文件名前缀，默认空，即 ``1.in``。
        in_suffix/out_suffix: 输入/输出后缀，默认 ``.in``/``.out``。
        seed: 随机种子。不传时自动生成并打印，设置后数据可复现。
        timeout: 单个数据点运行标程的超时时间（秒），默认 10。
        verbose: 是否打印进度，默认 True。
        strict: 标程失败时是否抛异常，默认 True。
        format: ``"flat"`` 通用平铺模式；``"hydro"`` 生成 Hydro config.yaml。
        compile: 是否自动编译 C/C++ 标程，默认 True。
        cwd: 编译/运行标程时的工作目录，默认当前目录。
        compile_args: 追加给编译器的参数。
        cxx/cc: 指定 C++/C 编译器。
        time_limit/memory_limit: Hydro 全局时间/内存限制。
        hydro_config: 额外写入 Hydro config.yaml 的全局字段。
    """

    def __init__(
        self,
        out_dir: Union[str, os.PathLike] = "testdata",
        *,
        std: Optional[Union[str, os.PathLike]] = None,
        prefix: str = "",
        in_suffix: str = ".in",
        out_suffix: str = ".out",
        seed: Optional[Union[int, str]] = None,
        timeout: Optional[float] = 10.0,
        verbose: bool = True,
        strict: bool = True,
        format: str = "flat",
        compile: bool = True,
        cwd: Optional[Union[str, os.PathLike]] = None,
        compile_args: Optional[Sequence[str]] = None,
        cxx: Optional[str] = None,
        cc: Optional[str] = None,
        time_limit: Optional[Union[int, float, str]] = None,
        memory_limit: Optional[Union[int, float, str]] = None,
        hydro_config: Optional[Dict[str, Any]] = None,
    ) -> None:
        self.out_dir = Path(out_dir)
        self.std = None if std is None else str(std)
        self.prefix = "" if prefix is None else str(prefix)
        if self.prefix:
            _validate_stem(self.prefix, "prefix")
        self.in_suffix = _normalize_suffix(in_suffix)
        self.out_suffix = _normalize_suffix(out_suffix)
        if self.in_suffix == self.out_suffix:
            raise ValueError("输入后缀和输出后缀不能相同")
        self.timeout = None if timeout is None else float(timeout)
        if self.timeout is not None and self.timeout <= 0:
            raise ValueError("timeout 必须大于 0，或传 None 表示不限制")
        self.verbose = bool(verbose)
        self.strict = bool(strict)
        self.format = str(format).lower()
        if self.format not in ("flat", "hydro"):
            raise ValueError("format 只能是 'flat' 或 'hydro'")
        self.compile = bool(compile)
        self.cwd = None if cwd is None else str(cwd)
        self.compile_args = [str(arg) for arg in (compile_args or ())]
        self.cxx = cxx
        self.cc = cc
        self.time_limit = time_limit
        self.memory_limit = memory_limit
        self.hydro_config = dict(hydro_config or {})
        if "subtasks" in self.hydro_config:
            raise ValueError("hydro_config 中不要直接提供 subtasks，请使用 t.subtask()")
        if self.format != "hydro" and (
            time_limit is not None
            or memory_limit is not None
            or self.hydro_config
        ):
            raise ValueError("time_limit/memory_limit/hydro_config 只在 format='hydro' 时可用")

        if seed is None:
            self.seed: Optional[int] = None
        elif isinstance(seed, int) and not isinstance(seed, bool):
            self.seed = seed
        else:
            self.seed = _stable_code(seed)

        self._cases: Dict[CaseId, Case] = {}
        self._subtasks: Dict[int, Subtask] = {}
        self._case_counter = 0
        self._subtask_counter = 0
        self._next_auto_case_id = 1
        self._written_files: List[Path] = []
        self._archives: List[Path] = []
        self.last_results: List[CaseResult] = []
        self.config_path: Optional[Path] = None

    # ------------------------------------------------------------------
    # 注册数据点/子任务
    # ------------------------------------------------------------------
    def subtask(
        self,
        id: Optional[int] = None,
        *,
        score: Optional[float] = None,
        name: Optional[str] = None,
        type: Optional[str] = None,
        time: Optional[Union[int, float, str]] = None,
        memory: Optional[Union[int, float, str]] = None,
        depends: Optional[Iterable[int]] = None,
    ) -> Subtask:
        """注册/更新一个子任务。

        可以先注册子任务再挂数据点，也可以先写 ``@t.case(..., subtask=1)``
        再补 ``t.subtask(1, score=30)``。Hydro 模式要求提供 ``score``。
        """
        if id is None:
            id = 1
            while id in self._subtasks:
                id += 1
        id = int(id)
        if id < 0:
            raise ValueError("子任务 id 不能为负数")
        actual_type = "min" if type is None else str(type)
        if actual_type not in ("min", "max", "sum"):
            raise ValueError("子任务 type 只能是 min/max/sum")
        dependencies: Optional[Tuple[int, ...]] = None
        if depends is not None:
            dependencies = tuple(int(d) for d in depends)
            if id in dependencies:
                raise ValueError(f"子任务 {id} 不能依赖自己")

        existing = self._subtasks.get(id)
        if existing is None:
            existing = Subtask(
                id=id,
                score=score,
                name=name,
                type=actual_type,
                time=time,
                memory=memory,
                depends=dependencies or (),
                order=self._subtask_counter,
            )
            self._subtask_counter += 1
            self._subtasks[id] = existing
            return existing

        # 已存在时只更新明确传入的字段
        if score is not None:
            existing.score = score
        if name is not None:
            existing.name = name
        if type is not None:
            existing.type = actual_type
        if time is not None:
            existing.time = time
        if memory is not None:
            existing.memory = memory
        if dependencies is not None:
            existing.depends = dependencies
        return existing

    add_subtask = subtask

    def _ensure_subtask(self, id: int) -> Subtask:
        if id not in self._subtasks:
            self._subtasks[id] = Subtask(id=id, order=self._subtask_counter)
            self._subtask_counter += 1
        return self._subtasks[id]

    def case(
        self,
        id: Optional[CaseId] = None,
        *,
        subtask: Optional[int] = None,
        name: Optional[str] = None,
        filename: Optional[str] = None,
        score: Optional[float] = None,
        seed: Optional[Union[int, str]] = None,
    ):
        """注册数据点的装饰器。

        用法::

            @t.case(1)
            def _(w): ...

            @t.case(2, subtask=1)
            def _(w, case):   # 也可以接收 case 对象
                ...
        """
        # 支持不带括号的 @t.case
        if callable(id) and not isinstance(id, (int, str)):
            func = id  # type: ignore[assignment]
            self.add_case(
                None,
                func,
                subtask=subtask,
                name=name,
                filename=filename,
                score=score,
                seed=seed,
            )
            return func

        def decorator(func: Callable[..., Any]):
            self.add_case(
                id,
                func,
                subtask=subtask,
                name=name,
                filename=filename,
                score=score,
                seed=seed,
            )
            return func

        return decorator

    def add_case(
        self,
        id: Optional[CaseId],
        func: Callable[..., Any],
        *,
        subtask: Optional[int] = None,
        name: Optional[str] = None,
        filename: Optional[str] = None,
        score: Optional[float] = None,
        seed: Optional[Union[int, str]] = None,
    ) -> Case:
        """以函数式方式注册数据点。"""
        if not callable(func):
            raise TypeError("数据点必须是可调用函数")
        if id is None:
            while self._next_auto_case_id in self._cases:
                self._next_auto_case_id += 1
            id = self._next_auto_case_id
            self._next_auto_case_id += 1
        if isinstance(id, bool) or not isinstance(id, (int, str)):
            raise TypeError("数据点 id 必须是整数或字符串")
        if isinstance(id, int) and id < 0:
            raise ValueError("数据点 id 不能为负数")
        if isinstance(id, str):
            _validate_stem(id, "数据点 id")
        if id in self._cases:
            raise ValueError(f"数据点 {id} 已注册")

        sub_id: Optional[int] = None
        if subtask is not None:
            sub_id = int(subtask)
            if sub_id < 0:
                raise ValueError("子任务 id 不能为负数")
            self._ensure_subtask(sub_id)

        stem = filename
        if stem is not None:
            stem = str(stem)
            for suffix in (self.in_suffix, self.out_suffix):
                if stem.endswith(suffix):
                    stem = stem[: -len(suffix)]
                    break
            _validate_stem(stem, "filename")

        new_case = Case(
            id=id,
            func=func,
            subtask=sub_id,
            name=name,
            filename=stem,
            score=score,
            seed=None if seed is None else _stable_code(seed),
            order=self._case_counter,
        )
        self._case_counter += 1
        self._cases[id] = new_case
        return new_case

    def cases(self) -> List[Case]:
        """按注册顺序返回所有数据点。"""
        return sorted(self._cases.values(), key=lambda c: c.order)

    # ------------------------------------------------------------------
    # 文件名与配置
    # ------------------------------------------------------------------
    def _out_path(self) -> Path:
        path = self.out_dir
        if not path.is_absolute():
            path = Path.cwd() / path
        return path

    def _sorted_subtasks(self) -> List[Subtask]:
        return sorted(self._subtasks.values(), key=lambda s: s.order)

    def _build_file_map(self) -> Tuple[Dict[CaseId, str], Dict[int, List[Case]]]:
        """计算每个数据点的文件名（不含后缀）以及子任务分组。"""
        cases = self.cases()
        file_map: Dict[CaseId, str] = {}
        groups: Dict[int, List[Case]] = {}

        if self.format == "hydro" and self._subtasks:
            for case in cases:
                if case.subtask is None:
                    raise ValueError(
                        f"Hydro 子任务模式下数据点 {case.id} 没有指定 subtask"
                    )
            for subtask in self._sorted_subtasks():
                group = [case for case in cases if case.subtask == subtask.id]
                groups[subtask.id] = group
                for local_index, case in enumerate(group, 1):
                    if case.filename is not None:
                        stem = case.filename
                    else:
                        # Hydro 推荐命名 data<子任务id>-<序号>，因此子任务模式忽略 prefix。
                        stem = f"data{subtask.id}-{local_index}"
                    file_map[case.id] = stem
        else:
            for case in cases:
                stem = case.filename or f"{self.prefix}{case.id}"
                file_map[case.id] = stem
                if case.subtask is not None:
                    groups.setdefault(case.subtask, []).append(case)

        # 检查文件名冲突（Windows 文件系统不区分大小写）
        seen: Dict[str, CaseId] = {}
        case_insensitive = os.name == "nt"
        for case_id, stem in file_map.items():
            key = stem.lower() if case_insensitive else stem
            if key in seen:
                raise ValueError(
                    f"数据点 {seen[key]} 与 {case_id} 的文件名冲突: {stem}"
                )
            seen[key] = case_id
        return file_map, groups

    def _validate(self) -> None:
        if not self._cases:
            raise ValueError("还没有注册任何数据点，请使用 @t.case(...) 或 t.add_case(...)")

        cases = self.cases()
        if self.format == "hydro":
            if self.subtask_count() > 0:
                ungrouped = [case.id for case in cases if case.subtask is None]
                if ungrouped:
                    raise ValueError(
                        "Hydro 子任务模式下所有数据点都必须属于某个子任务，"
                        f"未分组的数据点: {ungrouped}"
                    )
                for subtask in self._sorted_subtasks():
                    if not any(case.subtask == subtask.id for case in cases):
                        raise ValueError(f"子任务 {subtask.id} 没有任何数据点")
                for subtask in self._sorted_subtasks():
                    if subtask.score is None:
                        raise ValueError(
                            f"Hydro 子任务 {subtask.id} 必须设置 score，"
                            "例如 t.subtask(1, score=30)"
                        )
                    if not isinstance(subtask.score, (int, float)) or isinstance(
                        subtask.score, bool
                    ):
                        raise ValueError(
                            f"Hydro 子任务 {subtask.id} 的 score 必须是数字"
                        )
                    for dependency in subtask.depends:
                        if dependency not in self._subtasks:
                            raise ValueError(
                                f"子任务 {subtask.id} 依赖不存在的子任务 {dependency}"
                            )
                for case in cases:
                    if case.score is not None and (
                        not isinstance(case.score, (int, float))
                        or isinstance(case.score, bool)
                    ):
                        raise ValueError(f"数据点 {case.id} 的 score 必须是数字")
                self._check_dependency_cycles()
                if self.std is None:
                    raise ValueError(
                        "Hydro 模式需要提供 std 来生成 .out；"
                        "如果只想生成输入文件，请使用 format='flat'"
                    )
            elif self.std is None and (
                self.time_limit is not None
                or self.memory_limit is not None
                or self.hydro_config
            ):
                raise ValueError("Hydro 模式生成 config.yaml 时需要 std 生成输出文件")

    def _check_dependency_cycles(self) -> None:
        state: Dict[int, int] = {}  # 0=未访问, 1=访问中, 2=完成

        def visit(node: int) -> None:
            current = state.get(node, 0)
            if current == 1:
                raise ValueError(f"子任务依赖出现环，涉及子任务 {node}")
            if current == 2:
                return
            state[node] = 1
            for dep in self._subtasks[node].depends:
                visit(dep)
            state[node] = 2

        for subtask_id in self._subtasks:
            visit(subtask_id)

    def subtask_count(self) -> int:
        return len(self._subtasks)

    # ------------------------------------------------------------------
    # 主流程
    # ------------------------------------------------------------------
    def run(
        self,
        *,
        only: Optional[Union[CaseId, Iterable[CaseId]]] = None,
        zip: bool = False,
        zip_name: Optional[str] = None,
        clean: bool = False,
    ) -> List[CaseResult]:
        """生成数据。

        参数:
            only: 只生成指定 id 的数据点，便于调试；此时不会更新 config.yaml。
            zip: 生成完成后是否打包 zip。
            zip_name: zip 文件名；相对路径相对于输出目录，默认 ``data.zip``。
            clean: 生成前清理本对象上一次运行写出的文件。
        """
        self._validate()
        if clean:
            self.clean()
        out_dir = self._out_path()
        out_dir.mkdir(parents=True, exist_ok=True)
        self._written_files = []
        self.last_results = []
        self.config_path = None

        if self.seed is None:
            self.seed = secrets.randbits(32)
        if self.verbose:
            print(f"[ojtool] 输出目录: {out_dir}")
            print(f"[ojtool] 随机种子: {self.seed}")
            if self.std is None:
                print("[ojtool] 未指定标程，仅生成输入文件")
            else:
                print(f"[ojtool] 标程: {self.std}")

        program: Optional[StdProgram] = None
        if self.std is not None:
            program = StdProgram(
                self.std,
                compile=self.compile,
                cwd=self.cwd,
                cxx=self.cxx,
                cc=self.cc,
                compile_args=self.compile_args,
                verbose=self.verbose,
            )

        file_map, groups = self._build_file_map()
        cases = self.cases()
        selected = self._select_cases(cases, only)
        only_mode = only is not None

        start_all = time.perf_counter()
        for index, case in enumerate(selected, 1):
            case_label = f"{case.id} [{case.name}]" if case.name else str(case.id)
            in_stem = file_map[case.id]
            in_file = in_stem + self.in_suffix
            out_file = in_stem + self.out_suffix
            in_path = out_dir / in_file
            out_path = out_dir / out_file if program is not None else None
            case_seed = _case_seed(self.seed, case)
            case.runtime_seed = case_seed
            random.seed(case_seed)
            start = time.perf_counter()

            # 先写输入文件；这一步失败时删除半截文件，避免污染测试数据。
            try:
                with open(in_path, "w", encoding="utf-8", newline="\n") as fp:
                    writer = Writer(fp)
                    _call_case(case.func, writer, case)
                    writer.close()
            except Exception as exc:
                try:
                    in_path.unlink()
                except FileNotFoundError:
                    pass
                elapsed = time.perf_counter() - start
                if self.strict:
                    raise BuildError(f"生成数据点 {case.id} 失败: {exc}") from exc
                self._warn(f"生成数据点 {case.id} 失败: {exc}")
                self.last_results.append(
                    CaseResult(case, case_seed, None, None, elapsed, error=str(exc))
                )
                continue

            self._written_files.append(in_path)

            # 再运行标程写输出；标程失败时保留完整输入，方便排查。
            try:
                if program is not None and out_path is not None:
                    program.run(in_path, out_path, timeout=self.timeout)
                    self._written_files.append(out_path)
                    elapsed = time.perf_counter() - start
                    if out_path.stat().st_size == 0:
                        self._warn(f"数据点 {case.id} 的输出文件为空: {out_path}")
                    if self.verbose:
                        print(
                            f"[{index}/{len(selected)}] 数据点 {case_label} -> "
                            f"{in_file}, {out_file} ({elapsed:.3f}s)"
                        )
                    self.last_results.append(
                        CaseResult(case, case_seed, in_path, out_path, elapsed)
                    )
                else:
                    elapsed = time.perf_counter() - start
                    if self.verbose:
                        print(
                            f"[{index}/{len(selected)}] 数据点 {case_label} -> "
                            f"{in_file} ({elapsed:.3f}s)"
                        )
                    self.last_results.append(
                        CaseResult(case, case_seed, in_path, None, elapsed)
                    )
            except Exception as exc:
                elapsed = time.perf_counter() - start
                if self.strict:
                    raise BuildError(f"生成数据点 {case.id} 失败: {exc}") from exc
                self._warn(f"运行标程失败（数据点 {case.id}）: {exc}")
                self.last_results.append(
                    CaseResult(case, case_seed, in_path, None, elapsed, error=str(exc))
                )

        if not only_mode:
            failed = [result for result in self.last_results if result.error]
            if failed:
                self._warn(
                    f"有 {len(failed)} 个数据点失败，仍会写出配置文件，"
                    "但对应输出文件可能缺失"
                )
            self._write_metadata(out_dir, file_map, groups)

        if zip:
            zip_path = self.pack(zip_name)
            if self.verbose:
                print(f"[ojtool] 已打包: {zip_path}")

        if self.verbose:
            total = time.perf_counter() - start_all
            print(f"[ojtool] 完成，共 {len(selected)} 个数据点，用时 {total:.3f}s")

        return self.last_results

    build = run
    generate = run

    def _select_cases(
        self, cases: Sequence[Case], only: Optional[Union[CaseId, Iterable[CaseId]]]
    ) -> List[Case]:
        if only is None:
            return list(cases)
        if isinstance(only, (int, str)):
            wanted = {only}
        else:
            wanted = set(only)
        known = {case.id for case in cases}
        unknown = wanted - known
        if unknown:
            raise ValueError(f"only 中包含未注册的数据点: {sorted(unknown, key=str)}")
        return [case for case in cases if case.id in wanted]

    def _write_metadata(
        self,
        out_dir: Path,
        file_map: Dict[CaseId, str],
        groups: Dict[int, List[Case]],
    ) -> None:
        if self.format == "hydro":
            subtasks = self._sorted_subtasks()
            if not subtasks:
                # 没有 subtasks 时 Hydro 依赖自动识别；如果用户没有在
                # hydro_config 里显式提供 cases，就检查文件名是否满足规则。
                if "cases" not in self.hydro_config:
                    for case in self.cases():
                        stem = file_map[case.id]
                        if not is_hydro_auto_name(stem):
                            self._warn(
                                f"文件名 {stem}{self.in_suffix} 不符合 Hydro 自动识别规则"
                                "（字母前缀+数字），可能无法被识别；"
                                "建议使用子任务模式或数字 id。"
                            )
                if (
                    self.time_limit is None
                    and self.memory_limit is None
                    and not self.hydro_config
                ):
                    return
                text = build_hydro_config(
                    [],
                    {},
                    time_limit=self.time_limit,
                    memory_limit=self.memory_limit,
                    global_config=self.hydro_config,
                )
            else:
                cases_by_subtask: Dict[int, List[Tuple[Case, str, str]]] = {}
                for subtask in subtasks:
                    items: List[Tuple[Case, str, str]] = []
                    for case in groups.get(subtask.id, []):
                        stem = file_map[case.id]
                        items.append(
                            (case, stem + self.in_suffix, stem + self.out_suffix)
                        )
                    cases_by_subtask[subtask.id] = items
                text = build_hydro_config(
                    subtasks,
                    cases_by_subtask,
                    time_limit=self.time_limit,
                    memory_limit=self.memory_limit,
                    global_config=self.hydro_config,
                )
                total_score = sum(
                    float(subtask.score) for subtask in subtasks if subtask.score is not None
                )
                if abs(total_score - 100.0) > 1e-9:
                    self._warn(f"子任务总分是 {total_score:g}，不是 100 分")
            self.config_path = out_dir / "config.yaml"
            with open(self.config_path, "w", encoding="utf-8", newline="\n") as fp:
                fp.write(text)
            self._written_files.append(self.config_path)
            return

        # 通用模式：有子任务时额外写一份 subtasks.json
        if not self._subtasks:
            return
        subtasks_payload = []
        for subtask in self._sorted_subtasks():
            case_payload = []
            for case in groups.get(subtask.id, []):
                stem = file_map[case.id]
                case_payload.append(
                    {
                        "id": case.id,
                        "name": case.name,
                        "input": stem + self.in_suffix,
                        "output": stem + self.out_suffix,
                        "score": case.score,
                    }
                )
            subtasks_payload.append(
                {
                    "id": subtask.id,
                    "name": subtask.name,
                    "score": subtask.score,
                    "type": subtask.type,
                    "time": subtask.time,
                    "memory": subtask.memory,
                    "depends": list(subtask.depends),
                    "cases": case_payload,
                }
            )
        grouped_ids = {case.id for group in groups.values() for case in group}
        ungrouped = []
        for case in self.cases():
            if case.id not in grouped_ids:
                stem = file_map[case.id]
                ungrouped.append(
                    {
                        "id": case.id,
                        "name": case.name,
                        "input": stem + self.in_suffix,
                        "output": stem + self.out_suffix,
                        "score": case.score,
                    }
                )
        payload: Dict[str, Any] = {"seed": self.seed, "subtasks": subtasks_payload}
        if ungrouped:
            payload["ungrouped"] = ungrouped
        path = out_dir / "subtasks.json"
        with open(path, "w", encoding="utf-8", newline="\n") as fp:
            json.dump(payload, fp, ensure_ascii=False, indent=2)
            fp.write("\n")
        self._written_files.append(path)

    # ------------------------------------------------------------------
    # 打包/清理
    # ------------------------------------------------------------------
    def pack(self, zip_path: Optional[str] = None) -> Path:
        """把本次生成的 .in/.out 和配置打包为 zip。"""
        out_dir = self._out_path()
        if zip_path is None:
            target = out_dir / "data.zip"
        else:
            target = Path(zip_path)
            if not target.is_absolute():
                target = out_dir / target
        target.parent.mkdir(parents=True, exist_ok=True)
        target_resolved = target.resolve()
        files = [
            path
            for path in self._written_files
            if path.exists() and path.resolve() != target_resolved
        ]
        if not files:
            raise ValueError("没有可打包的文件，请先运行 run()")
        with zipfile.ZipFile(target, "w", compression=zipfile.ZIP_DEFLATED) as archive:
            for path in files:
                try:
                    arcname = path.resolve().relative_to(out_dir.resolve()).as_posix()
                except ValueError:
                    arcname = path.name
                archive.write(path, arcname=arcname)
        if target_resolved not in {path.resolve() for path in self._archives}:
            self._archives.append(target)
        return target

    def clean(self) -> int:
        """删除本对象上一次运行写出的文件和打包产物，返回删除数量。"""
        removed = 0
        for path in list(self._written_files) + list(self._archives):
            try:
                path.unlink()
                removed += 1
            except FileNotFoundError:
                pass
        self._written_files = []
        self._archives = []
        self.config_path = None
        return removed

    def _warn(self, message: str) -> None:
        print(f"[ojtool] 警告: {message}", file=sys.stderr)


# 兼容常用命名
Generator = TestData
