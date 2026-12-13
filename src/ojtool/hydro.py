"""
Hydro OJ 测试数据配置生成。

Hydro 在 ``testdata/config.yaml`` 中用 ``subtasks`` 描述子任务，例如::

    time: 1s
    memory: 256m
    subtasks:
      - id: 1
        score: 30
        type: min
        cases:
          - input: data1-1.in
            output: data1-1.out
      - id: 2
        score: 70
        if: [1]
        cases:
          - input: data2-1.in
            output: data2-1.out

本模块只依赖标准库，自带一个精简 YAML 输出器，避免引入 PyYAML 依赖。
"""

from __future__ import annotations

import json
import re
from typing import Any, Dict, List, Optional, Sequence, Tuple


_SAFE_YAML = re.compile(r"^[A-Za-z_][A-Za-z0-9_.\-]*$")
_YAML_RESERVED = {
    "true",
    "false",
    "yes",
    "no",
    "on",
    "off",
    "null",
    "~",
}
_SUBTASK_TYPES = {"min", "max", "sum"}


def _is_scalar(value: Any) -> bool:
    return value is None or isinstance(value, (str, int, float, bool))


def _format_scalar(value: Any) -> str:
    if value is None:
        return "null"
    if isinstance(value, bool):
        return "true" if value else "false"
    if isinstance(value, (int, float)):
        return repr(value)
    text = str(value)
    if _SAFE_YAML.match(text) and text.lower() not in _YAML_RESERVED:
        return text
    return json.dumps(text, ensure_ascii=False)


def _format_key(key: Any) -> str:
    text = str(key)
    if _SAFE_YAML.match(text) and text.lower() not in _YAML_RESERVED:
        return text
    return json.dumps(text, ensure_ascii=False)


def _dump_list(items: Sequence[Any], indent: int, out: List[str]) -> None:
    for item in items:
        if _is_scalar(item):
            out.append(" " * indent + "- " + _format_scalar(item))
        elif isinstance(item, dict):
            _dump_dict(item, indent + 2, out, first_prefix=" " * indent + "- ")
        elif isinstance(item, (list, tuple)):
            out.append(" " * indent + "-")
            _dump_list(item, indent + 2, out)
        else:
            out.append(" " * indent + "- " + _format_scalar(item))


def _dump_dict(
    mapping: Dict[Any, Any],
    indent: int,
    out: List[str],
    first_prefix: Optional[str] = None,
) -> None:
    for index, (key, value) in enumerate(mapping.items()):
        prefix = first_prefix if (index == 0 and first_prefix is not None) else " " * indent
        key_text = _format_key(key)
        if _is_scalar(value):
            out.append(prefix + key_text + ": " + _format_scalar(value))
        elif isinstance(value, dict):
            if not value:
                out.append(prefix + key_text + ": {}")
            else:
                out.append(prefix + key_text + ":")
                _dump_dict(value, indent + 2, out)
        elif isinstance(value, (list, tuple)):
            if not value:
                out.append(prefix + key_text + ": []")
            elif all(_is_scalar(item) for item in value):
                inline = ", ".join(_format_scalar(item) for item in value)
                out.append(prefix + key_text + ": [" + inline + "]")
            else:
                out.append(prefix + key_text + ":")
                _dump_list(value, indent + 2, out)
        else:
            # 其它对象退化为字符串
            out.append(prefix + key_text + ": " + _format_scalar(value))


def dump_yaml(data: Dict[Any, Any]) -> str:
    """把基础 Python 结构输出为 YAML 文本。"""
    lines: List[str] = []
    _dump_dict(data, 0, lines)
    return "\n".join(lines) + ("\n" if lines else "")


def format_time(value: Any) -> str:
    """数字按秒转成 ``Ns``，字符串原样返回。"""
    if isinstance(value, str):
        return value
    return f"{value:g}s"


def format_memory(value: Any) -> str:
    """数字按 MB 转成 ``Nm``，字符串原样返回。"""
    if isinstance(value, str):
        return value
    return f"{value:g}m"


def build_hydro_config(
    subtasks: Sequence[Any],
    cases_by_subtask: Dict[int, Sequence[Tuple[Any, str, str]]],
    *,
    time_limit: Optional[Any] = None,
    memory_limit: Optional[Any] = None,
    global_config: Optional[Dict[str, Any]] = None,
) -> str:
    """生成 Hydro ``config.yaml`` 内容。

    参数:
        subtasks: 子任务对象序列（需有 ``id``、``score``、``type``、``time``、
            ``memory``、``depends`` 属性）。
        cases_by_subtask: ``{子任务 id: [(case, 输入文件名, 输出文件名), ...]}``。
        time_limit/memory_limit: 全局时间/内存限制。
        global_config: 额外写入 config.yaml 的全局字段，如 ``checker_type``。
    """
    config: Dict[str, Any] = {}
    if time_limit is not None:
        config["time"] = format_time(time_limit)
    if memory_limit is not None:
        config["memory"] = format_memory(memory_limit)
    if global_config:
        extra = dict(global_config)
        if "subtasks" in extra:
            raise ValueError("global_config 中不要直接提供 subtasks，请使用 TestData.subtask()")
        config.update(extra)

    subtask_configs: List[Dict[str, Any]] = []
    for subtask in subtasks:
        score = getattr(subtask, "score", None)
        if score is None:
            raise ValueError(
                f"Hydro 子任务 {getattr(subtask, 'id', '?')} 必须设置 score，"
                "例如 t.subtask(1, score=30)"
            )
        if not isinstance(score, (int, float)) or isinstance(score, bool):
            raise ValueError(f"子任务 score 必须是数字，收到 {score!r}")
        subtype = getattr(subtask, "type", "min")
        if subtype not in _SUBTASK_TYPES:
            raise ValueError(
                f"子任务 {subtask.id} 的 type 必须是 min/max/sum 之一，收到 {subtype!r}"
            )

        item: Dict[str, Any] = {"id": subtask.id, "score": score, "type": subtype}
        if getattr(subtask, "time", None) is not None:
            item["time"] = format_time(subtask.time)
        if getattr(subtask, "memory", None) is not None:
            item["memory"] = format_memory(subtask.memory)
        depends = tuple(getattr(subtask, "depends", ()) or ())
        if depends:
            item["if"] = list(depends)

        cases = list(cases_by_subtask.get(subtask.id, ()))
        if not cases:
            raise ValueError(f"Hydro 子任务 {subtask.id} 没有任何测试点")
        case_configs: List[Dict[str, Any]] = []
        for case, in_name, out_name in cases:
            case_item: Dict[str, Any] = {"input": in_name, "output": out_name}
            case_score = getattr(case, "score", None)
            if case_score is not None:
                if not isinstance(case_score, (int, float)) or isinstance(case_score, bool):
                    raise ValueError(f"数据点 {case.id} 的 score 必须是数字")
                case_item["score"] = case_score
            case_configs.append(case_item)
        item["cases"] = case_configs
        subtask_configs.append(item)

    if subtask_configs:
        config["subtasks"] = subtask_configs
    return dump_yaml(config)


def is_hydro_auto_name(stem: str) -> bool:
    """判断文件名是否满足 Hydro 自动识别规则（字母前缀 + 数字）。"""
    return re.fullmatch(r"[A-Za-z]*[0-9]+", stem) is not None
