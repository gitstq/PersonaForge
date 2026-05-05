"""
工具函数模块

提供项目中通用的辅助函数。
"""

import os
import re
import json
import hashlib
from datetime import datetime
from typing import Any, Dict, List, Optional


def ensure_dir(path: str) -> str:
    """确保目录存在，不存在则创建。

    Args:
        path: 目录路径

    Returns:
        目录路径
    """
    os.makedirs(path, exist_ok=True)
    return path


def generate_id(prefix: str = "") -> str:
    """生成唯一标识符。

    Args:
        prefix: ID前缀

    Returns:
        带前缀的唯一ID
    """
    timestamp = datetime.now().strftime("%Y%m%d%H%M%S")
    random_part = hashlib.md5(str(os.urandom(16)).encode()).hexdigest()[:8]
    if prefix:
        return f"{prefix}_{timestamp}_{random_part}"
    return f"{timestamp}_{random_part}"


def format_timestamp(dt: Optional[datetime] = None, fmt: str = "%Y-%m-%d %H:%M:%S") -> str:
    """格式化时间戳。

    Args:
        dt: datetime对象，为None时使用当前时间
        fmt: 格式化字符串

    Returns:
        格式化后的时间字符串
    """
    if dt is None:
        dt = datetime.now()
    return dt.strftime(fmt)


def truncate_text(text: str, max_length: int = 100, suffix: str = "...") -> str:
    """截断文本到指定长度。

    Args:
        text: 原始文本
        max_length: 最大长度
        suffix: 截断后缀

    Returns:
        截断后的文本
    """
    if len(text) <= max_length:
        return text
    return text[: max_length - len(suffix)] + suffix


def count_tokens_approx(text: str) -> int:
    """粗略估算文本的token数量（中文约1.5字/token，英文约4字符/token）。

    Args:
        text: 输入文本

    Returns:
        估算的token数量
    """
    chinese_chars = len(re.findall(r'[\u4e00-\u9fff]', text))
    other_chars = len(text) - chinese_chars
    return int(chinese_chars / 1.5 + other_chars / 4)


def safe_json_loads(text: str, default: Any = None) -> Any:
    """安全地解析JSON字符串。

    Args:
        text: JSON字符串
        default: 解析失败时的默认返回值

    Returns:
        解析结果或默认值
    """
    try:
        return json.loads(text)
    except (json.JSONDecodeError, TypeError):
        return default


def validate_file_path(path: str, must_exist: bool = True) -> str:
    """验证文件路径。

    Args:
        path: 文件路径
        must_exist: 是否要求文件必须存在

    Returns:
        绝对路径

    Raises:
        FileNotFoundError: 文件不存在且must_exist为True
        ValueError: 路径无效
    """
    if not path or not path.strip():
        raise ValueError("文件路径不能为空")
    abs_path = os.path.abspath(path)
    if must_exist and not os.path.exists(abs_path):
        raise FileNotFoundError(f"文件不存在: {abs_path}")
    return abs_path


def chunk_list(lst: List[Any], chunk_size: int) -> List[List[Any]]:
    """将列表分割成指定大小的块。

    Args:
        lst: 原始列表
        chunk_size: 每块大小

    Returns:
        分割后的列表
    """
    if chunk_size <= 0:
        raise ValueError("chunk_size必须大于0")
    return [lst[i : i + chunk_size] for i in range(0, len(lst), chunk_size)]


def print_progress(current: int, total: int, prefix: str = "进度", bar_length: int = 40) -> None:
    """在终端打印进度条。

    Args:
        current: 当前进度
        total: 总数
        prefix: 前缀文本
        bar_length: 进度条长度
    """
    if total == 0:
        percent = 100.0
    else:
        percent = current / total * 100
    filled = int(bar_length * current / total) if total > 0 else bar_length
    bar = "=" * filled + "-" * (bar_length - filled)
    print(f"\r{prefix}: [{bar}] {percent:.1f}% ({current}/{total})", end="", flush=True)
    if current >= total:
        print()


def parse_yaml_simple(content: str) -> Dict[str, Any]:
    """简易YAML解析器，支持基本的键值对和嵌套结构。
    注意：这不是完整的YAML解析器，仅支持项目所需的简单格式。

    Args:
        content: YAML格式文本

    Returns:
        解析后的字典
    """
    result: Dict[str, Any] = {}
    current_dict = result
    stack: List[tuple] = []
    current_indent = 0

    for line in content.split("\n"):
        stripped = line.strip()
        if not stripped or stripped.startswith("#"):
            continue

        indent = len(line) - len(line.lstrip())

        if ":" in stripped:
            key, _, value = stripped.partition(":")
            key = key.strip()
            value = value.strip()

            # 处理嵌套层级
            if indent > current_indent:
                stack.append((current_dict, current_indent))
                current_indent = indent
            elif indent < current_indent:
                while stack and stack[-1][1] >= indent:
                    current_dict, current_indent = stack.pop()

            # 解析值
            if not value:
                # 子字典
                current_dict[key] = {}
                current_dict = current_dict[key]
            elif value.startswith("[") and value.endswith("]"):
                # 列表
                items = value[1:-1].split(",")
                current_dict[key] = [item.strip().strip("'\"") for item in items if item.strip()]
            elif value.lower() in ("true", "yes"):
                current_dict[key] = True
            elif value.lower() in ("false", "no"):
                current_dict[key] = False
            elif value.isdigit():
                current_dict[key] = int(value)
            elif value.replace(".", "", 1).isdigit() and value.count(".") == 1:
                current_dict[key] = float(value)
            else:
                current_dict[key] = value.strip("'\"")

    return result


def get_file_extension(path: str) -> str:
    """获取文件扩展名（小写）。

    Args:
        path: 文件路径

    Returns:
        小写的文件扩展名（不含点号）
    """
    _, ext = os.path.splitext(path)
    return ext.lower().lstrip(".")


def estimate_cost(tokens: int, model: str = "gpt-3.5-turbo") -> float:
    """估算API调用成本。

    Args:
        tokens: token数量
        model: 模型名称

    Returns:
        估算成本（美元）
    """
    # 简单的成本估算表
    cost_per_1k = {
        "gpt-3.5-turbo": 0.002,
        "gpt-4": 0.03,
        "gpt-4-turbo": 0.01,
        "claude-3-opus": 0.015,
        "claude-3-sonnet": 0.003,
        "claude-3-haiku": 0.00025,
    }
    rate = cost_per_1k.get(model, 0.002)
    return tokens / 1000 * rate
