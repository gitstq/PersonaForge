"""
数据导出适配器基类

定义所有聊天记录解析适配器的统一接口。
"""

import os
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import Dict, List, Optional

from ..utils.logger import LoggerMixin


@dataclass
class ChatRecord:
    """统一的聊天记录格式。

    Attributes:
        role: 角色（user/assistant）
        content: 消息内容
        timestamp: 时间戳
        sender_name: 发送者名称
        metadata: 额外元数据
    """

    role: str
    content: str
    timestamp: str = ""
    sender_name: str = ""
    metadata: Dict = field(default_factory=dict)

    def to_dict(self) -> Dict[str, str]:
        """转换为字典格式。

        Returns:
            包含role、content、timestamp的字典
        """
        return {
            "role": self.role,
            "content": self.content,
            "timestamp": self.timestamp,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, str]) -> "ChatRecord":
        """从字典创建记录。

        Args:
            data: 包含role和content的字典

        Returns:
            ChatRecord实例
        """
        return cls(
            role=data.get("role", "user"),
            content=data.get("content", ""),
            timestamp=data.get("timestamp", ""),
            sender_name=data.get("sender_name", ""),
        )


class BaseAdapter(ABC, LoggerMixin):
    """聊天记录解析适配器基类。"""

    # 适配器支持的文件扩展名
    supported_extensions: List[str] = []

    def __init__(self, user_name: str = "user", assistant_name: str = "assistant"):
        """初始化适配器。

        Args:
            user_name: 用户名称（用于识别user角色）
            assistant_name: 助手名称（用于识别assistant角色）
        """
        self.user_name = user_name
        self.assistant_name = assistant_name

    @abstractmethod
    def parse(self, file_path: str) -> List[ChatRecord]:
        """解析聊天记录文件。

        Args:
            file_path: 文件路径

        Returns:
            聊天记录列表

        Raises:
            FileNotFoundError: 文件不存在
            ValueError: 文件格式不支持
        """
        ...

    @abstractmethod
    def parse_content(self, content: str) -> List[ChatRecord]:
        """解析聊天记录内容字符串。

        Args:
            content: 聊天记录文本内容

        Returns:
            聊天记录列表
        """
        ...

    def _validate_file(self, file_path: str) -> str:
        """验证文件是否存在且格式正确。

        Args:
            file_path: 文件路径

        Returns:
            绝对路径

        Raises:
            FileNotFoundError: 文件不存在
            ValueError: 文件格式不支持
        """
        if not os.path.exists(file_path):
            raise FileNotFoundError(f"文件不存在: {file_path}")

        abs_path = os.path.abspath(file_path)
        ext = os.path.splitext(abs_path)[1].lower()

        if self.supported_extensions and ext not in self.supported_extensions:
            raise ValueError(
                f"不支持的文件格式: {ext}。"
                f"支持的格式: {', '.join(self.supported_extensions)}"
            )

        return abs_path

    def _determine_role(self, sender: str) -> str:
        """根据发送者名称确定角色。

        Args:
            sender: 发送者名称

        Returns:
            角色（user或assistant）
        """
        if sender == self.user_name:
            return "user"
        elif sender == self.assistant_name:
            return "assistant"
        else:
            # 默认将非用户消息视为assistant
            return "assistant"

    def _clean_content(self, content: str) -> str:
        """清理消息内容。

        Args:
            content: 原始内容

        Returns:
            清理后的内容
        """
        # 去除首尾空白
        content = content.strip()
        # 去除多余空行
        lines = [line for line in content.split("\n") if line.strip()]
        return "\n".join(lines)
