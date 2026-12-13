"""
旧版 ``IO`` API 兼容层。

新版主推 :class:`ojtool.TestData`，但旧脚本仍然可以直接使用::

    from ojtool import IO

    io = IO(2, std="std.cpp")
    class T:
        def data_1(self, i):
            io.writeln([1, 2, 3])
        def data_2(self, i):
            io.writeln([4, 5, 6])

    io.done(T())

兼容层会把旧 API 转接到新的 TestData 实现，同时保留以下差异：

- 标程失败时旧版只打印错误并继续，新版兼容层也使用 ``strict=False``；
- ``IN``/``OUT`` 两个旧内部缓冲区不再填充，只保留属性。
"""

from __future__ import annotations

import os
import sys
from pathlib import Path
from typing import Any, Callable, List, Optional

from .core import TestData
from .writer import Writer


class IO:
    """旧版数据生成入口（兼容保留）。

    参数含义与旧版一致：
        data_count: 数据点个数。
        prefix: 文件名前缀。
        std: 标程，Windows 下无后缀时自动补 .exe。
        save_path: 输出目录，默认 tmp/。
        suffix_in/suffix_out: 输入/输出后缀。
        debug: 是否打印进度。
    """

    def __init__(
        self,
        data_count: int,
        prefix: str = "",
        std: str = "std",
        save_path: str = "tmp/",
        suffix_in: str = ".in",
        suffix_out: str = ".out",
        debug: bool = True,
    ) -> None:
        data_count = int(data_count)
        if data_count <= 0:
            raise ValueError("data_count 必须大于 0")
        self.data_count = data_count
        self.debug = bool(debug)
        self.prefix = "" if prefix is None else str(prefix)
        self.suffix_in = str(suffix_in)
        self.suffix_out = str(suffix_out)
        self.IN: List[Any] = []
        self.OUT: List[Any] = []
        self.FILES: List[str] = []
        self._active_writer: Optional[Writer] = None

        script_dir = self.getRunningScriptPath()
        save_path_obj = Path(save_path)
        if not save_path_obj.is_absolute():
            save_path_obj = script_dir / save_path_obj
        self.save_path = str(save_path_obj)

        std_obj = Path(std).expanduser()
        if not std_obj.is_absolute():
            std_obj = script_dir / std_obj
        if os.name == "nt":
            if std_obj.suffix.lower() == ".exe" or std_obj.exists():
                self.std = str(std_obj)
            elif std_obj.suffix == "":
                # 兼容旧版 std -> std.exe 的写法
                self.std = str(std_obj.with_name(std_obj.name + ".exe"))
            else:
                self.std = str(std_obj)
        else:
            self.std = str(std_obj)

    def getRunningScriptPath(self) -> Path:
        """返回当前执行脚本所在目录。"""
        main = sys.modules.get("__main__")
        script = getattr(main, "__file__", None) or sys.argv[0]
        if not script:
            return Path.cwd()
        try:
            return Path(script).resolve().parent
        except OSError:
            return Path.cwd()

    def resetIO(self) -> None:
        """清空旧版内部缓冲区。"""
        self.IN = []
        self.OUT = []

    def write(self, *params: Any, **keys: Any) -> None:
        """向当前数据点追加内容，不换行。"""
        if self._active_writer is None:
            raise RuntimeError(
                "io.write() 只能在 io.done(obj) 调用的数据点方法中使用；"
                "新代码建议改用 TestData + Writer。"
            )
        self._active_writer.write(*params)

    def writeln(self, *params: Any) -> None:
        """向当前数据点追加内容并换行。"""
        if self._active_writer is None:
            raise RuntimeError(
                "io.writeln() 只能在 io.done(obj) 调用的数据点方法中使用；"
                "新代码建议改用 TestData + Writer。"
            )
        self._active_writer.writeln(*params)

    def done(self, o: Any, zip: bool = False) -> None:
        """按旧版约定生成数据：调用 obj.data_1 ... 或 obj.default。"""
        testdata = TestData(
            out_dir=self.save_path,
            std=self.std,
            prefix=self.prefix,
            in_suffix=self.suffix_in,
            out_suffix=self.suffix_out,
            verbose=self.debug,
            strict=False,
        )

        registered = 0
        for case_id in range(1, self.data_count + 1):
            method: Optional[Callable[..., Any]] = None
            method_name = f"data_{case_id}"
            candidate = getattr(o, method_name, None)
            if callable(candidate):
                method = candidate
            else:
                default = getattr(o, "default", None)
                if callable(default):
                    method = default
            if method is None:
                continue

            def runner(
                writer: Writer,
                case: Any,
                _method: Callable[..., Any] = method,
                _case_id: int = case_id,
            ) -> None:
                previous = self._active_writer
                self._active_writer = writer
                try:
                    _method(_case_id)
                finally:
                    self._active_writer = previous

            testdata.add_case(case_id, runner)
            registered += 1

        if registered == 0:
            raise ValueError(
                "没有找到任何 data_1 ... 或 default 方法，请检查传入的对象。"
            )

        zip_name = f"{self.prefix}.zip" if self.prefix else "data.zip"
        testdata.run(zip=zip, zip_name=zip_name)

        self.FILES = []
        for result in testdata.last_results:
            if result.input_path is not None:
                self.FILES.append(str(result.input_path))
            if result.output_path is not None:
                self.FILES.append(str(result.output_path))
