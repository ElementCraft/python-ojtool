"""
标程编译与运行。

支持：

- ``.py``：用当前 Python 解释器运行；
- ``.cpp/.cc/.cxx``：自动调用 g++/clang++ 编译（按修改时间缓存）；
- ``.c``：自动调用 gcc/clang 编译；
- 已编译好的可执行文件。

运行时使用文件重定向，不经过 shell，跨平台且不会被路径中的空格影响。
"""

from __future__ import annotations

import os
import shlex
import shutil
import subprocess
import sys
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Optional, Sequence


CPP_SUFFIXES = {".cpp", ".cc", ".cxx", ".c++", ".cp"}
C_SUFFIXES = {".c"}


class StdProgramError(RuntimeError):
    """标程编译或运行失败。"""


@dataclass
class RunResult:
    returncode: int
    stderr: str
    elapsed: float
    command: Sequence[str]


def _resolve_path(path: str, cwd: Optional[str]) -> Path:
    raw = Path(path).expanduser()
    if not raw.is_absolute():
        base = Path(cwd) if cwd else Path.cwd()
        raw = base / raw
    if not raw.exists() and raw.suffix == "" and os.name == "nt":
        # 兼容旧版 std -> std.exe 的写法
        candidate = raw.with_name(raw.name + ".exe")
        if candidate.exists():
            raw = candidate
    return raw.resolve()


def _find_compiler(
    explicit: Optional[str], env_name: str, candidates: Sequence[str]
) -> Sequence[str]:
    if explicit:
        found = shutil.which(explicit) or (explicit if Path(explicit).exists() else None)
        if found:
            return [found]
        raise StdProgramError(f"找不到编译器: {explicit}")
    env_value = os.environ.get(env_name)
    if env_value:
        # 支持 CXX="ccache g++" 这类带参数的写法
        parts = shlex.split(env_value, posix=(os.name != "nt"))
        if parts:
            found = shutil.which(parts[0]) or (parts[0] if Path(parts[0]).exists() else None)
            if found:
                return [found] + parts[1:]
    for name in candidates:
        found = shutil.which(name)
        if found:
            return [found]
    raise StdProgramError(
        f"找不到编译器（尝试过 {', '.join(candidates)}）。请安装 MinGW/g++，"
        f"或设置环境变量 {env_name}，或直接传入已编译的可执行文件。"
    )


def _decode(data: Optional[bytes]) -> str:
    if not data:
        return ""
    for encoding in ("utf-8", "gbk", "latin-1"):
        try:
            return data.decode(encoding).strip()
        except UnicodeDecodeError:
            continue
    return data.decode("utf-8", errors="replace").strip()


class StdProgram:
    """封装标程的编译与单次运行。"""

    def __init__(
        self,
        path: str,
        *,
        compile: bool = True,
        cwd: Optional[str] = None,
        cxx: Optional[str] = None,
        cc: Optional[str] = None,
        compile_args: Optional[Sequence[str]] = None,
        verbose: bool = True,
    ) -> None:
        self.source = _resolve_path(path, cwd)
        self.compile = compile
        self.cwd = cwd
        self.cxx = cxx
        self.cc = cc
        self.compile_args = list(compile_args or ())
        self.verbose = verbose
        self.command = self._prepare()

    # ------------------------------------------------------------------
    # 准备命令
    # ------------------------------------------------------------------
    def _prepare(self) -> Sequence[str]:
        source = self.source
        if not source.exists():
            raise FileNotFoundError(
                f"找不到标程: {source}\n"
                "请检查路径，或传入 .cpp/.c/.py 源文件让 ojtool 自动处理。"
            )
        if source.is_dir():
            raise StdProgramError(f"标程路径是目录，不是文件: {source}")

        # 在 Unix 上大写 .C 通常表示 C++ 源文件
        suffix = ".cpp" if source.suffix == ".C" else source.suffix.lower()
        if suffix == ".py":
            return [sys.executable, str(source)]
        if suffix in CPP_SUFFIXES:
            executable = self._executable_path(source)
            self._ensure_compiled(source, executable, "c++")
            return [str(executable)]
        if suffix in C_SUFFIXES:
            executable = self._executable_path(source)
            self._ensure_compiled(source, executable, "c")
            return [str(executable)]
        if suffix == ".java":
            raise StdProgramError(
                "暂不支持自动编译 Java 标程，请先手动编译，或改用 C++/Python 标程。"
            )
        # 已编译程序，或用户自定义的可执行文件
        return [str(source)]

    @staticmethod
    def _executable_path(source: Path) -> Path:
        if os.name == "nt":
            return source.with_name(source.stem + ".exe")
        return source.with_name(source.stem)

    def _ensure_compiled(self, source: Path, executable: Path, language: str) -> None:
        if executable.exists() and executable.stat().st_mtime >= source.stat().st_mtime:
            return
        if not self.compile:
            raise StdProgramError(
                f"标程 {source.name} 需要先编译为 {executable.name}，但 compile=False。"
            )
        if language == "c":
            compiler = _find_compiler(self.cc, "CC", ("gcc", "clang", "cc"))
            std_flag = "-std=c11"
        else:
            compiler = _find_compiler(self.cxx, "CXX", ("g++", "clang++", "c++"))
            std_flag = "-std=c++17"

        command = (
            list(compiler)
            + [str(source), "-O2", std_flag, "-o", str(executable)]
            + self.compile_args
        )
        if self.verbose:
            print(f"编译标程: {' '.join(command)}")
        try:
            process = subprocess.run(
                command,
                cwd=self.cwd,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
            )
        except OSError as exc:
            raise StdProgramError(f"调用编译器失败: {exc}") from exc
        if process.returncode != 0:
            message = _decode(process.stderr) or _decode(process.stdout)
            raise StdProgramError(
                f"标程编译失败（退出码 {process.returncode}）。\n{message}"
            )
        if not executable.exists():
            raise StdProgramError(f"编译完成但未找到输出文件: {executable}")

    # ------------------------------------------------------------------
    # 运行
    # ------------------------------------------------------------------
    def run(
        self,
        input_path: str,
        output_path: str,
        *,
        timeout: Optional[float] = None,
    ) -> RunResult:
        """运行标程，把 ``input_path`` 重定向到 stdin，stdout 写入 ``output_path``。"""
        in_path = Path(input_path)
        out_path = Path(output_path)
        out_path.parent.mkdir(parents=True, exist_ok=True)
        temp_path = out_path.with_name(out_path.name + ".tmp")

        # 删除旧输出，避免标程失败时留下上一次的 .out 被误当成新结果。
        for stale in (temp_path, out_path):
            try:
                stale.unlink()
            except FileNotFoundError:
                pass

        env = os.environ.copy()
        env.setdefault("PYTHONIOENCODING", "utf-8")
        start = time.perf_counter()
        try:
            with open(in_path, "rb") as fin, open(temp_path, "wb") as fout:
                process = subprocess.run(
                    list(self.command),
                    stdin=fin,
                    stdout=fout,
                    stderr=subprocess.PIPE,
                    timeout=timeout,
                    cwd=self.cwd,
                    env=env,
                )
        except subprocess.TimeoutExpired:
            try:
                temp_path.unlink()
            except FileNotFoundError:
                pass
            raise StdProgramError(
                f"标程运行超时（超过 {timeout} 秒）。"
            ) from None
        except OSError as exc:
            try:
                temp_path.unlink()
            except FileNotFoundError:
                pass
            raise StdProgramError(f"启动标程失败: {exc}") from exc

        elapsed = time.perf_counter() - start
        stderr = _decode(process.stderr)
        if process.returncode != 0:
            try:
                temp_path.unlink()
            except FileNotFoundError:
                pass
            detail = f"\n{stderr}" if stderr else ""
            raise StdProgramError(
                f"标程返回非零退出码 {process.returncode}。{detail}"
            )
        os.replace(temp_path, out_path)
        return RunResult(
            returncode=process.returncode,
            stderr=stderr,
            elapsed=elapsed,
            command=list(self.command),
        )
