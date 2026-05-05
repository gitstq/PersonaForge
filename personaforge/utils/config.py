"""
配置管理模块

管理PersonaForge的全局配置，支持YAML配置文件和环境变量。
"""

import os
from typing import Any, Dict, Optional

from .helpers import parse_yaml_simple, ensure_dir


# 默认配置
DEFAULT_CONFIG = {
    "llm": {
        "default_backend": "openai",
        "openai": {
            "api_key": "",
            "base_url": "https://api.openai.com/v1",
            "model": "gpt-3.5-turbo",
            "temperature": 0.7,
            "max_tokens": 2048,
        },
        "anthropic": {
            "api_key": "",
            "model": "claude-3-sonnet-20240229",
            "temperature": 0.7,
            "max_tokens": 2048,
        },
        "ollama": {
            "base_url": "http://localhost:11434",
            "model": "llama3",
            "temperature": 0.7,
            "max_tokens": 2048,
        },
    },
    "training": {
        "max_messages": 500,
        "min_messages": 20,
        "few_shot_count": 10,
        "analysis_sample_size": 100,
    },
    "privacy": {
        "strict_mode": False,
        "custom_words": [],
        "detect_phone": True,
        "detect_email": True,
        "detect_id_card": True,
        "detect_bank_card": True,
        "detect_address": True,
    },
    "storage": {
        "db_path": "~/.personaforge/personaforge.db",
        "data_dir": "~/.personaforge/data",
    },
    "deploy": {
        "web_host": "0.0.0.0",
        "web_port": 8080,
    },
}


class Config:
    """配置管理类，支持从YAML文件加载配置，合并默认值。"""

    def __init__(self, config_path: Optional[str] = None):
        """初始化配置管理器。

        Args:
            config_path: 配置文件路径，为None则使用默认配置
        """
        self._data: Dict[str, Any] = {}
        self._config_path: Optional[str] = None
        # 加载默认配置
        self._data = self._deep_copy(DEFAULT_CONFIG)
        # 加载用户配置
        if config_path:
            self.load(config_path)

    def _deep_copy(self, d: Dict[str, Any]) -> Dict[str, Any]:
        """简易深拷贝字典。

        Args:
            d: 源字典

        Returns:
            深拷贝后的字典
        """
        result = {}
        for k, v in d.items():
            if isinstance(v, dict):
                result[k] = self._deep_copy(v)
            else:
                result[k] = v
        return result

    def _deep_merge(self, base: Dict[str, Any], override: Dict[str, Any]) -> Dict[str, Any]:
        """深度合并两个字典，override中的值覆盖base中的值。

        Args:
            base: 基础字典
            override: 覆盖字典

        Returns:
            合并后的字典
        """
        result = self._deep_copy(base)
        for key, value in override.items():
            if key in result and isinstance(result[key], dict) and isinstance(value, dict):
                result[key] = self._deep_merge(result[key], value)
            else:
                result[key] = value
        return result

    def load(self, config_path: str) -> None:
        """从YAML文件加载配置。

        Args:
            config_path: 配置文件路径

        Raises:
            FileNotFoundError: 配置文件不存在
        """
        if not os.path.exists(config_path):
            raise FileNotFoundError(f"配置文件不存在: {config_path}")

        self._config_path = config_path
        with open(config_path, "r", encoding="utf-8") as f:
            content = f.read()

        user_config = parse_yaml_simple(content)
        self._data = self._deep_merge(self._data, user_config)

    def save(self, config_path: Optional[str] = None) -> None:
        """将当前配置保存到YAML文件。

        Args:
            config_path: 保存路径，为None则使用加载时的路径
        """
        path = config_path or self._config_path
        if not path:
            raise ValueError("未指定配置文件路径")

        ensure_dir(os.path.dirname(path))
        with open(path, "w", encoding="utf-8") as f:
            self._write_dict(f, self._data, 0)

    def _write_dict(self, f, d: Dict[str, Any], indent: int) -> None:
        """将字典写入文件（YAML格式）。

        Args:
            f: 文件对象
            d: 字典
            indent: 缩进级别
        """
        prefix = "  " * indent
        for key, value in d.items():
            if isinstance(value, dict):
                f.write(f"{prefix}{key}:\n")
                self._write_dict(f, value, indent + 1)
            elif isinstance(value, list):
                items = ", ".join(str(item) for item in value)
                f.write(f"{prefix}{key}: [{items}]\n")
            elif isinstance(value, bool):
                f.write(f"{prefix}{key}: {'true' if value else 'false'}\n")
            elif isinstance(value, str) and (" " in value or ":" in value):
                f.write(f'{prefix}{key}: "{value}"\n')
            else:
                f.write(f"{prefix}{key}: {value}\n")

    def get(self, key_path: str, default: Any = None) -> Any:
        """通过点分隔的路径获取配置值。

        Args:
            key_path: 配置路径，如 "llm.openai.api_key"
            default: 默认值

        Returns:
            配置值
        """
        keys = key_path.split(".")
        value: Any = self._data
        for key in keys:
            if isinstance(value, dict) and key in value:
                value = value[key]
            else:
                return default
        return value

    def set(self, key_path: str, value: Any) -> None:
        """通过点分隔的路径设置配置值。

        Args:
            key_path: 配置路径
            value: 要设置的值
        """
        keys = key_path.split(".")
        d = self._data
        for key in keys[:-1]:
            if key not in d or not isinstance(d[key], dict):
                d[key] = {}
            d = d[key]
        d[keys[-1]] = value

    @property
    def data(self) -> Dict[str, Any]:
        """获取完整配置数据。"""
        return self._deep_copy(self._data)

    def get_db_path(self) -> str:
        """获取数据库文件路径（展开~为用户主目录）。

        Returns:
            数据库文件的绝对路径
        """
        path = self.get("storage.db_path", "~/.personaforge/personaforge.db")
        return os.path.expanduser(path)

    def get_data_dir(self) -> str:
        """获取数据目录路径。

        Returns:
            数据目录的绝对路径
        """
        path = self.get("storage.data_dir", "~/.personaforge/data")
        return os.path.expanduser(path)

    def get_llm_backend(self, backend: Optional[str] = None) -> str:
        """获取LLM后端名称。

        Args:
            backend: 指定的后端名称，为None则使用默认

        Returns:
            后端名称
        """
        return backend or self.get("llm.default_backend", "openai")

    def get_llm_config(self, backend: Optional[str] = None) -> Dict[str, Any]:
        """获取指定LLM后端的配置。

        Args:
            backend: 后端名称

        Returns:
            后端配置字典
        """
        name = self.get_llm_backend(backend)
        return self.get(f"llm.{name}", {})

    def __repr__(self) -> str:
        return f"Config(path={self._config_path})"
