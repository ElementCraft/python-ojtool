"""
输入数据写入器。

Writer 负责把 Python 对象写成 OJ 常见的空格分隔、换行分隔的文本格式。
它同时兼容旧版 ``IO.write`` / ``IO.writeln`` 的语义：

- ``write`` 向当前行追加内容，不换行；
- ``writeln`` / ``line`` 向当前行追加内容并换行；
- 列表、元组会被递归展开，元素之间用分隔符连接；
- 文件末尾会自动补一个换行符，避免部分评测机读入最后一行时出错。
"""

from __future__ import annotations

import os
from typing import Any, Callable, Iterable, Optional, TextIO, Union


PathLike = Union[str, "os.PathLike[str]"]


def _flatten(value: Any) -> Iterable[Any]:
    """递归展开 list/tuple，字符串等其它类型视为一个整体。"""
    if isinstance(value, (list, tuple)):
        for item in value:
            yield from _flatten(item)
    else:
        yield value


class Writer:
    """面向文本文件的输入数据写入器。

    参数:
        file: 已打开的可写文本文件，或文件路径。
        sep: 同一行内元素间的默认分隔符，默认一个空格。
        ensure_final_newline: 关闭时若最后一行没有换行符，是否自动补上。
        fmt: 可选的值格式化函数，默认使用 ``str``。例如 ``lambda x: f"{x:.2f}"``。

    示例::

        with Writer("1.in") as w:
            w.line(3)              # 3\\n
            w.line([1, 2, 3])      # 1 2 3\\n
            w.write("A")
            w.writeln("B")         # A B\\n
    """

    def __init__(
        self,
        file: Union[TextIO, PathLike],
        sep: str = " ",
        ensure_final_newline: bool = True,
        fmt: Optional[Callable[[Any], str]] = None,
    ) -> None:
        self.sep = sep
        self.ensure_final_newline = ensure_final_newline
        self.fmt = fmt or str
        self._owns_file = isinstance(file, (str, os.PathLike))
        if self._owns_file:
            # newline="\n" 保证在 Windows 上也生成 LF，不受平台换行转换影响。
            self._fp: TextIO = open(file, "w", encoding="utf-8", newline="\n")
        else:
            self._fp = file  # type: ignore[assignment]
        self._line_open = False
        self._closed = False

    # ------------------------------------------------------------------
    # 基础输出
    # ------------------------------------------------------------------
    def _format(self, value: Any) -> str:
        return self.fmt(value)

    def write(self, *values: Any, sep: Optional[str] = None) -> "Writer":
        """向当前行追加内容，不换行。"""
        self._check_open()
        actual_sep = self.sep if sep is None else sep
        for value in values:
            for item in _flatten(value):
                if self._line_open:
                    self._fp.write(actual_sep)
                self._fp.write(self._format(item))
                self._line_open = True
        return self

    def writeln(self, *values: Any, sep: Optional[str] = None) -> "Writer":
        """向当前行追加内容并换行；不传参数时输出一个空行。"""
        self._check_open()
        self.write(*values, sep=sep)
        self._fp.write("\n")
        self._line_open = False
        return self

    # 更符合新版直觉的别名
    line = writeln

    def lines(self, rows: Iterable[Any], sep: Optional[str] = None) -> "Writer":
        """逐行写入多行数据，常用于矩阵、边集、邻接表。"""
        for row in rows:
            self.writeln(row, sep=sep)
        return self

    # 语义化别名
    matrix = lines
    edges = lines

    def raw(self, text: str) -> "Writer":
        """原样写入一段文本，不做任何转义或分隔处理。"""
        self._check_open()
        self._fp.write(text)
        if text:
            self._line_open = not text.endswith("\n")
        return self

    def endl(self) -> "Writer":
        """显式输出一个换行符。"""
        return self.writeln()

    # ------------------------------------------------------------------
    # 生命周期
    # ------------------------------------------------------------------
    def _check_open(self) -> None:
        if self._closed:
            raise ValueError("Writer 已关闭，不能继续写入。")

    def flush(self) -> None:
        self._fp.flush()

    def close(self) -> None:
        """关闭写入器；必要时补齐末尾换行并关闭文件。"""
        if self._closed:
            return
        if self.ensure_final_newline and self._line_open:
            self._fp.write("\n")
            self._line_open = False
        if self._owns_file:
            self._fp.close()
        else:
            self._fp.flush()
        self._closed = True

    @property
    def closed(self) -> bool:
        return self._closed

    def __enter__(self) -> "Writer":
        return self

    def __exit__(self, exc_type: Any, exc: Any, tb: Any) -> None:
        self.close()

    def __repr__(self) -> str:  # pragma: no cover - 仅调试展示
        return f"Writer(sep={self.sep!r}, closed={self._closed})"
