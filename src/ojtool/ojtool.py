"""
旧版模块入口。

保留 ``from ojtool.ojtool import IO`` 的兼容性。新代码请使用::

    from ojtool import TestData
"""

from .legacy import IO

__all__ = ["IO"]
