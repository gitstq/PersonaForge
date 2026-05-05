"""
QQ聊天记录解析适配器

支持解析QQ导出的文本格式聊天记录。
"""

import os
import re
from datetime import datetime
from typing import List

from .base import BaseAdapter, ChatRecord


class QQAdapter(BaseAdapter):
    """QQ聊天记录解析适配器。

    支持的格式：
    - QQ消息管理器导出的TXT格式
    - 常见的QQ聊天记录文本格式
    """

    supported_extensions = [".txt", ".text"]

    # 常见的QQ聊天记录时间格式
    TIMESTAMP_PATTERNS = [
        # 2024-01-01 12:00:00
        r"(\d{4}-\d{2}-\d{2}\s+\d{1,2}:\d{2}(?::\d{2})?)",
        # 2024/01/01 12:00:00
        r"(\d{4}/\d{2}/\d{2}\s+\d{1,2}:\d{2}(?::\d{2})?)",
        # 2024年1月1日 12:00:00
        r"(\d{4}年\d{1,2}月\d{1,2}日\s+\d{1,2}:\d{2}(?::\d{2})?)",
        # 12:00:00
        r"(?<!\d)(\d{1,2}:\d{2}(?::\d{2})?)(?!\d)",
    ]

    def __init__(
        self,
        user_name: str = "user",
        assistant_name: str = "assistant",
        encoding: str = "utf-8",
    ):
        """初始化QQ适配器。

        Args:
            user_name: 用户名称
            assistant_name: 助手名称
            encoding: 文件编码
        """
        super().__init__(user_name, assistant_name)
        self.encoding = encoding

    def parse(self, file_path: str) -> List[ChatRecord]:
        """解析QQ聊天记录文件。

        Args:
            file_path: 文件路径

        Returns:
            聊天记录列表
        """
        abs_path = self._validate_file(file_path)

        # 尝试多种编码
        content = None
        for enc in [self.encoding, "utf-8", "gbk", "gb2312", "gb18030", "big5"]:
            try:
                with open(abs_path, "r", encoding=enc) as f:
                    content = f.read()
                break
            except (UnicodeDecodeError, UnicodeError):
                continue

        if content is None:
            raise ValueError(f"无法解码文件: {file_path}，请检查文件编码")

        return self.parse_content(content)

    def parse_content(self, content: str) -> List[ChatRecord]:
        """解析聊天记录内容。

        支持多种QQ聊天记录格式：
        1. 格式1: 2024-01-01 12:00:00 用户名
                   消息内容
        2. 格式2: 用户名 2024-01-01 12:00:00
                   消息内容
        3. 格式3: [2024-01-01 12:00:00] 用户名: 消息内容

        Args:
            content: 聊天记录文本

        Returns:
            聊天记录列表
        """
        records: List[ChatRecord] = []

        # 尝试多种解析模式
        patterns = [
            # 格式1: 时间 + 用户名 + 换行 + 内容
            re.compile(
                r'(\d{4}[-/]\d{2}[-/]\d{2}\s+\d{1,2}:\d{2}(?::\d{2})?)\s+(.+?)\n(.+?)(?=\n\d{4}[-/]\d{2}[-/]\d{2}|\Z)',
                re.DOTALL,
            ),
            # 格式2: 用户名 + 时间 + 内容（单行）
            re.compile(
                r'(.+?)\s+(\d{4}[-/]\d{2}[-/]\d{2}\s+\d{1,2}:\d{2}(?::\d{2})?)\s*[:：]\s*(.+)',
            ),
            # 格式3: [时间] 用户名: 内容
            re.compile(
                r'\[(\d{4}[-/]\d{2}[-/]\d{2}\s+\d{1,2}:\d{2}(?::\d{2})?)\]\s*(.+?)\s*[:：]\s*(.+)',
            ),
            # 格式4: 时间 用户名: 内容（单行）
            re.compile(
                r'(\d{4}[-/]\d{2}[-/]\d{2}\s+\d{1,2}:\d{2}(?::\d{2})?)\s+(.+?)\s*[:：]\s*(.+)',
            ),
        ]

        for pattern in patterns:
            matches = pattern.findall(content)
            if matches:
                for match in matches:
                    if len(match) == 3:
                        field1, field2, field3 = match
                        # 判断哪个是时间
                        if re.match(r'\d{4}[-/]\d{2}[-/]\d{2}', field1.strip()):
                            timestamp = field1.strip()
                            sender = field2.strip()
                            msg_content = field3.strip()
                        elif re.match(r'\d{4}[-/]\d{2}[-/]\d{2}', field2.strip()):
                            sender = field1.strip()
                            timestamp = field2.strip()
                            msg_content = field3.strip()
                        else:
                            continue
                    elif len(match) == 2:
                        # 格式1: (时间+用户名, 内容)
                        header, msg_content = match
                        msg_content = msg_content.strip()
                        # 从header中分离时间和用户名
                        time_match = re.search(
                            r'(\d{4}[-/]\d{2}[-/]\d{2}\s+\d{1,2}:\d{2}(?::\d{2})?)\s+(.+)',
                            header,
                        )
                        if time_match:
                            timestamp = time_match.group(1)
                            sender = time_match.group(2).strip()
                        else:
                            continue
                    else:
                        continue

                    if not msg_content or self._is_system_message(msg_content):
                        continue

                    role = self._determine_role(sender)
                    records.append(ChatRecord(
                        role=role,
                        content=self._clean_content(msg_content),
                        timestamp=timestamp,
                        sender_name=sender,
                    ))

                if records:
                    break

        # 如果以上模式都不匹配，尝试逐行解析
        if not records:
            records = self._parse_line_by_line(content)

        self.log_info(f"QQ解析完成: {len(records)}条记录")
        return records

    def _parse_line_by_line(self, content: str) -> List[ChatRecord]:
        """逐行解析聊天记录。

        Args:
            content: 聊天记录文本

        Returns:
            聊天记录列表
        """
        records: List[ChatRecord] = []
        lines = content.split("\n")

        i = 0
        while i < len(lines):
            line = lines[i].strip()
            if not line:
                i += 1
                continue

            # 尝试匹配 "时间 用户名" 的行
            match = re.match(
                r'(\d{4}[-/]\d{2}[-/]\d{2}\s+\d{1,2}:\d{2}(?::\d{2})?)\s+(.+)',
                line,
            )
            if match:
                timestamp = match.group(1)
                sender = match.group(2).strip().rstrip(":：")

                # 收集后续行作为消息内容
                msg_lines = []
                i += 1
                while i < len(lines):
                    next_line = lines[i].strip()
                    if not next_line:
                        i += 1
                        continue
                    # 检查是否是新的消息开始
                    if re.match(r'\d{4}[-/]\d{2}[-/]\d{2}\s+\d{1,2}:\d{2}', next_line):
                        break
                    # 检查是否是时间行（只有时间没有内容）
                    time_only = re.match(r'^(\d{1,2}:\d{2}(?::\d{2})?)$', next_line)
                    if time_only:
                        i += 1
                        continue
                    msg_lines.append(next_line)
                    i += 1

                msg_content = "\n".join(msg_lines).strip()
                if msg_content and not self._is_system_message(msg_content):
                    role = self._determine_role(sender)
                    records.append(ChatRecord(
                        role=role,
                        content=self._clean_content(msg_content),
                        timestamp=timestamp,
                        sender_name=sender,
                    ))
            else:
                i += 1

        return records

    def _is_system_message(self, content: str) -> bool:
        """判断是否为系统消息。

        Args:
            content: 消息内容

        Returns:
            是否为系统消息
        """
        system_keywords = [
            "以下是新消息", "以上是聊天记录",
            "撤回了一条消息", "红包", "转账",
            "系统提示", "---", "===", "...",
            "图片", "[图片]", "[语音]", "[视频]",
            "[文件]", "[位置]", "[名片]",
        ]
        # 纯图片/语音/视频消息标记
        if re.match(r'^\[[\u4e00-\u9fff]+\]$', content.strip()):
            return True
        return any(kw in content for kw in system_keywords)
