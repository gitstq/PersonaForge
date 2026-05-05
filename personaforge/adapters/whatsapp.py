"""
WhatsApp聊天记录解析适配器

支持解析WhatsApp导出的TXT格式聊天记录。
"""

import os
import re
from typing import List

from .base import BaseAdapter, ChatRecord


class WhatsAppAdapter(BaseAdapter):
    """WhatsApp聊天记录解析适配器。

    支持的格式：
    - WhatsApp导出的TXT格式（带时间戳）
    - WhatsApp聊天备份格式
    """

    supported_extensions = [".txt", ".text"]

    # WhatsApp时间戳格式
    # 格式1: 1/1/24, 12:00 - 用户名: 消息内容
    # 格式2: 2024-01-01, 12:00:00 - 用户名: 消息内容
    # 格式3: [1/1/24, 12:00] 用户名: 消息内容
    TIMESTAMP_PATTERN = re.compile(
        r'^(?:\[)?'
        r'(\d{1,2}/\d{1,2}/\d{2,4}(?:,\s*\d{1,2}:\d{2}(?::\d{2})?)?'
        r'|\d{4}-\d{2}-\d{2},?\s*\d{1,2}:\d{2}(?::\d{2})?)'
        r'(?:\])?\s*[-–—]\s*'
        r'(.+?):\s*(.+)$'
    )

    # 系统消息模式
    SYSTEM_MESSAGE_PATTERN = re.compile(
        r'^[\d/\-,\s:\[\]]+[-–—]\s*.+$'
    )

    def __init__(
        self,
        user_name: str = "user",
        assistant_name: str = "assistant",
        encoding: str = "utf-8",
    ):
        """初始化WhatsApp适配器。

        Args:
            user_name: 用户名称
            assistant_name: 助手名称
            encoding: 文件编码
        """
        super().__init__(user_name, assistant_name)
        self.encoding = encoding

    def parse(self, file_path: str) -> List[ChatRecord]:
        """解析WhatsApp聊天记录文件。

        Args:
            file_path: 文件路径

        Returns:
            聊天记录列表
        """
        abs_path = self._validate_file(file_path)

        # 尝试多种编码
        content = None
        for enc in [self.encoding, "utf-8", "utf-8-sig", "latin-1"]:
            try:
                with open(abs_path, "r", encoding=enc) as f:
                    content = f.read()
                break
            except (UnicodeDecodeError, UnicodeError):
                continue

        if content is None:
            raise ValueError(f"无法解码文件: {file_path}")

        return self.parse_content(content)

    def parse_content(self, content: str) -> List[ChatRecord]:
        """解析聊天记录内容。

        WhatsApp导出格式示例：
        1/1/24, 12:00 - 用户名: 消息内容
        2024-01-01, 12:00:00 - 用户名: 消息内容
        [1/1/24, 12:00] 用户名: 消息内容

        Args:
            content: 聊天记录文本

        Returns:
            聊天记录列表
        """
        records: List[ChatRecord] = []
        lines = content.split("\n")

        i = 0
        while i < len(lines):
            line = lines[i]
            stripped = line.strip()

            if not stripped:
                i += 1
                continue

            # 尝试匹配消息行
            match = self.TIMESTAMP_PATTERN.match(stripped)
            if match:
                timestamp_raw = match.group(1)
                sender = match.group(2).strip()
                msg_content = match.group(3).strip()

                # 收集多行消息（WhatsApp中长消息可能跨行）
                i += 1
                while i < len(lines):
                    next_line = lines[i].strip()
                    if not next_line:
                        i += 1
                        continue
                    # 检查是否是新消息的开始
                    if self.TIMESTAMP_PATTERN.match(next_line):
                        break
                    # 检查是否是加密通知等系统消息
                    if self._is_system_line(next_line):
                        i += 1
                        continue
                    msg_content += "\n" + next_line
                    i += 1

                # 清理内容
                msg_content = self._clean_content(msg_content)

                if not msg_content or self._is_system_message(msg_content):
                    continue

                # 标准化时间戳
                timestamp = self._normalize_timestamp(timestamp_raw)

                role = self._determine_role(sender)
                records.append(ChatRecord(
                    role=role,
                    content=msg_content,
                    timestamp=timestamp,
                    sender_name=sender,
                ))
            else:
                # 可能是上一条消息的延续
                if records and not self._is_system_line(stripped):
                    records[-1] = ChatRecord(
                        role=records[-1].role,
                        content=records[-1].content + "\n" + stripped,
                        timestamp=records[-1].timestamp,
                        sender_name=records[-1].sender_name,
                        metadata=records[-1].metadata,
                    )
                i += 1

        self.log_info(f"WhatsApp解析完成: {len(records)}条记录")
        return records

    def _normalize_timestamp(self, timestamp: str) -> str:
        """标准化WhatsApp时间戳格式。

        Args:
            timestamp: 原始时间戳

        Returns:
            标准化后的时间戳
        """
        # 1/1/24, 12:00 -> 2024-01-01 12:00:00
        match = re.match(r'(\d{1,2})/(\d{1,2})/(\d{2,4}),?\s*(\d{1,2}:\d{2}(?::\d{2})?)', timestamp)
        if match:
            month, day, year, time_str = match.groups()
            if len(year) == 2:
                year = "20" + year
            return f"{year}-{month.zfill(2)}-{day.zfill(2)} {time_str}"

        # 2024-01-01, 12:00:00 -> 2024-01-01 12:00:00
        timestamp = re.sub(r',', '', timestamp)
        return timestamp.strip()

    def _is_system_line(self, line: str) -> bool:
        """判断是否为系统行（非消息行）。

        Args:
            line: 行内容

        Returns:
            是否为系统行
        """
        system_patterns = [
            r'^Messages and calls are end-to-end encrypted',
            r'^Messages you send to this chat',
            r'^<Media omitted>',
            r'^\.+\s*$',
            r'^今天\s+',
            r'^昨天\s+',
            r'^\d{4}年\d{1,2}月\d{1,2}日',
        ]
        return any(re.match(p, line) for p in system_patterns)

    def _is_system_message(self, content: str) -> bool:
        """判断是否为系统消息。

        Args:
            content: 消息内容

        Returns:
            是否为系统消息
        """
        system_keywords = [
            "<Media omitted>",
            "image omitted",
            "video omitted",
            "audio omitted",
            "document omitted",
            "location omitted",
            "contact omitted",
            "sticker omitted",
            "GIF omitted",
            "Messages and calls are end-to-end encrypted",
            "security code changed",
            "changed the subject",
            "changed this group",
            "added you",
            "left",
            "joined using",
            "changed the group",
        ]
        content_lower = content.lower()
        return any(kw.lower() in content_lower for kw in system_keywords)
