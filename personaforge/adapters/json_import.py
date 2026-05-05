"""
通用JSON导入适配器

支持自定义JSON格式的聊天记录导入。
"""

import json
import os
from typing import Any, Dict, List, Optional

from .base import BaseAdapter, ChatRecord


class JSONImportAdapter(BaseAdapter):
    """通用JSON导入适配器。

    支持多种JSON格式：
    1. OpenAI格式: [{"role": "user", "content": "..."}, ...]
    2. 自定义格式: 通过字段映射配置
    3. 嵌套格式: {"messages": [...], "metadata": {...}}
    """

    supported_extensions = [".json"]

    def __init__(
        self,
        user_name: str = "user",
        assistant_name: str = "assistant",
        role_field: str = "role",
        content_field: str = "content",
        timestamp_field: str = "timestamp",
        messages_key: str = "",
    ):
        """初始化JSON导入适配器。

        Args:
            user_name: 用户名称
            assistant_name: 助手名称
            role_field: 角色字段名
            content_field: 内容字段名
            timestamp_field: 时间戳字段名
            messages_key: 消息列表的键名（为空则自动检测）
        """
        super().__init__(user_name, assistant_name)
        self.role_field = role_field
        self.content_field = content_field
        self.timestamp_field = timestamp_field
        self.messages_key = messages_key

    def parse(self, file_path: str) -> List[ChatRecord]:
        """解析JSON聊天记录文件。

        Args:
            file_path: JSON文件路径

        Returns:
            聊天记录列表
        """
        abs_path = self._validate_file(file_path)

        with open(abs_path, "r", encoding="utf-8") as f:
            data = json.load(f)

        return self._parse_data(data)

    def parse_content(self, content: str) -> List[ChatRecord]:
        """解析JSON格式文本。

        Args:
            content: JSON文本

        Returns:
            聊天记录列表
        """
        data = json.loads(content)
        return self._parse_data(data)

    def _parse_data(self, data: Any) -> List[ChatRecord]:
        """解析JSON数据。

        Args:
            data: JSON数据（可以是列表或字典）

        Returns:
            聊天记录列表
        """
        # 如果是列表，直接作为消息列表处理
        if isinstance(data, list):
            return self._parse_message_list(data)

        # 如果是字典，查找消息列表
        if isinstance(data, dict):
            # 查找消息列表的键
            messages = self._find_messages(data)
            if messages:
                return self._parse_message_list(messages)

            # 尝试将字典本身作为单条消息
            if self.content_field in data:
                return [self._parse_single_message(data)]

        self.log_warning("JSON数据中未找到有效的消息列表")
        return []

    def _find_messages(self, data: Dict) -> Optional[List]:
        """在字典中查找消息列表。

        Args:
            data: 字典数据

        Returns:
            消息列表或None
        """
        # 如果指定了messages_key
        if self.messages_key and self.messages_key in data:
            value = data[self.messages_key]
            if isinstance(value, list):
                return value

        # 常见的消息列表键名
        common_keys = [
            "messages", "data", "conversations", "chats",
            "history", "records", "items", "results",
        ]
        for key in common_keys:
            if key in data and isinstance(data[key], list):
                return data[key]

        return None

    def _parse_message_list(self, messages: List) -> List[ChatRecord]:
        """解析消息列表。

        Args:
            messages: 消息字典列表

        Returns:
            聊天记录列表
        """
        records: List[ChatRecord] = []

        for msg in messages:
            if not isinstance(msg, dict):
                continue

            record = self._parse_single_message(msg)
            if record and record.content:
                records.append(record)

        self.log_info(f"JSON导入完成: {len(records)}条记录")
        return records

    def _parse_single_message(self, msg: Dict) -> Optional[ChatRecord]:
        """解析单条消息。

        Args:
            msg: 消息字典

        Returns:
            ChatRecord或None
        """
        # 提取角色
        role = msg.get(self.role_field, "")
        if not role:
            # 尝试其他常见字段名
            for alt_key in ["type", "speaker", "from", "sender", "author"]:
                if alt_key in msg:
                    role = msg[alt_key]
                    break

        # 标准化角色
        role = self._normalize_role(role)

        # 提取内容
        content = msg.get(self.content_field, "")
        if not content:
            # 尝试其他常见字段名
            for alt_key in ["text", "body", "message", "msg"]:
                if alt_key in msg:
                    content = msg[alt_key]
                    break

        if not content:
            return None

        # 处理内容为列表的情况
        if isinstance(content, list):
            parts = []
            for item in content:
                if isinstance(item, str):
                    parts.append(item)
                elif isinstance(item, dict) and "text" in item:
                    parts.append(item["text"])
            content = " ".join(parts)

        if not isinstance(content, str):
            content = str(content)

        # 提取时间戳
        timestamp = msg.get(self.timestamp_field, "")
        if not timestamp:
            for alt_key in ["time", "date", "created_at", "sent_at"]:
                if alt_key in msg:
                    timestamp = msg[alt_key]
                    break

        # 提取发送者名称
        sender_name = msg.get("sender_name", "") or msg.get("name", "") or msg.get("from", "")

        return ChatRecord(
            role=role,
            content=self._clean_content(content),
            timestamp=str(timestamp),
            sender_name=str(sender_name),
            metadata=msg,
        )

    def _normalize_role(self, role: str) -> str:
        """标准化角色名称。

        Args:
            role: 原始角色

        Returns:
            标准化后的角色（user/assistant）
        """
        role_lower = str(role).lower().strip()

        # 直接匹配
        if role_lower in ("user", "human", "me", "我", "发送者", "sender"):
            return "user"
        if role_lower in ("assistant", "bot", "ai", "system", "回复", "助手"):
            return "assistant"

        # 通过名称匹配
        if role_lower == self.user_name.lower():
            return "user"
        if role_lower == self.assistant_name.lower():
            return "assistant"

        # 默认
        return "user"
