"""
Telegram聊天记录解析适配器

支持解析Telegram导出的JSON格式聊天记录。
"""

import json
import os
from typing import Dict, List, Optional

from .base import BaseAdapter, ChatRecord


class TelegramAdapter(BaseAdapter):
    """Telegram聊天记录解析适配器。

    支持的格式：
    - Telegram Desktop导出的result.json
    - Telegram API导出的JSON格式
    """

    supported_extensions = [".json"]

    def __init__(
        self,
        user_name: str = "user",
        assistant_name: str = "assistant",
        user_id: Optional[int] = None,
    ):
        """初始化Telegram适配器。

        Args:
            user_name: 用户名称
            assistant_name: 助手名称
            user_id: 用户ID（用于精确识别消息发送者）
        """
        super().__init__(user_name, assistant_name)
        self.user_id = user_id

    def parse(self, file_path: str) -> List[ChatRecord]:
        """解析Telegram聊天记录文件。

        Args:
            file_path: JSON文件路径

        Returns:
            聊天记录列表
        """
        abs_path = self._validate_file(file_path)

        with open(abs_path, "r", encoding="utf-8") as f:
            data = json.load(f)

        return self._parse_telegram_data(data)

    def parse_content(self, content: str) -> List[ChatRecord]:
        """解析聊天记录内容。

        Args:
            content: JSON格式文本

        Returns:
            聊天记录列表
        """
        data = json.loads(content)
        return self._parse_telegram_data(data)

    def _parse_telegram_data(self, data: Dict) -> List[ChatRecord]:
        """解析Telegram导出数据。

        Telegram导出的JSON格式：
        {
            "name": "Chat Name",
            "type": "personal_chat",
            "id": 123456789,
            "messages": [
                {
                    "id": 1,
                    "type": "message",
                    "date": "2024-01-01T12:00:00",
                    "from": "Sender Name",
                    "from_id": "user123456",
                    "text": "消息内容"
                }
            ]
        }

        Args:
            data: Telegram导出的JSON数据

        Returns:
            聊天记录列表
        """
        records: List[ChatRecord] = []

        # 获取消息列表
        messages = data.get("messages", [])

        # 构建用户ID到名称的映射
        user_map: Dict[str, str] = {}
        if "users" in data:
            for user in data["users"]:
                uid = str(user.get("id", ""))
                name = user.get("name", "") or user.get("first_name", "") + " " + user.get("last_name", "")
                user_map[uid] = name.strip()

        for msg in messages:
            # 跳过非消息类型
            msg_type = msg.get("type", "")
            if msg_type not in ("message", ""):
                continue

            # 提取文本内容
            text = self._extract_text(msg.get("text", ""))
            if not text:
                continue

            # 跳过系统消息
            if self._is_system_message(msg):
                continue

            # 提取发送者信息
            sender = msg.get("from", "")
            from_id = msg.get("from_id", "")

            # 如果有user_map，尝试补充名称
            if not sender and from_id:
                sender = user_map.get(str(from_id), "")

            # 确定角色
            if self.user_id and from_id:
                role = "user" if str(from_id) == str(self.user_id) else "assistant"
            else:
                role = self._determine_role(sender)

            # 提取时间戳
            timestamp = msg.get("date", "")

            records.append(ChatRecord(
                role=role,
                content=self._clean_content(text),
                timestamp=timestamp,
                sender_name=sender,
                metadata={
                    "msg_id": msg.get("id"),
                    "from_id": from_id,
                    "reply_to": msg.get("reply_to_message_id"),
                },
            ))

        self.log_info(f"Telegram解析完成: {len(records)}条记录")
        return records

    def _extract_text(self, text) -> str:
        """提取消息文本内容。

        Telegram的text字段可能是字符串或列表（包含不同格式的文本片段）。

        Args:
            text: 文本字段

        Returns:
            纯文本内容
        """
        if isinstance(text, str):
            return text.strip()

        if isinstance(text, list):
            parts = []
            for item in text:
                if isinstance(item, str):
                    parts.append(item)
                elif isinstance(item, dict):
                    if item.get("type") == "text_link":
                        parts.append(item.get("text", ""))
                    elif item.get("type") == "plain":
                        parts.append(item.get("text", ""))
                    elif "text" in item:
                        parts.append(item["text"])
            return " ".join(parts).strip()

        return ""

    def _is_system_message(self, msg: Dict) -> bool:
        """判断是否为系统消息。

        Args:
            msg: 消息字典

        Returns:
            是否为系统消息
        """
        # 没有发送者的通常是系统消息
        if not msg.get("from") and not msg.get("from_id"):
            return True

        # 检查特定类型
        msg_type = msg.get("type", "")
        system_types = {
            "service", "action", "date",
            "unread", "theme", "photo",
            "video", "voice_message", "animation",
            "sticker", "video_message", "dice",
            "call",
        }
        if msg_type in system_types:
            return True

        # 检查action字段
        action = msg.get("action", "")
        if action:
            return True

        return False
