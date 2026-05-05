"""
微信聊天记录解析适配器

支持解析微信导出的CSV和HTML格式聊天记录。
"""

import csv
import html
import os
import re
from io import StringIO
from typing import Dict, List, Optional

from .base import BaseAdapter, ChatRecord


class WeChatAdapter(BaseAdapter):
    """微信聊天记录解析适配器。

    支持的格式：
    - CSV格式（微信PC端导出）
    - HTML格式（微信备份导出）
    """

    supported_extensions = [".csv", ".html", ".htm"]

    def __init__(
        self,
        user_name: str = "user",
        assistant_name: str = "assistant",
        encoding: str = "utf-8-sig",
    ):
        """初始化微信适配器。

        Args:
            user_name: 用户名称
            assistant_name: 助手名称
            encoding: 文件编码
        """
        super().__init__(user_name, assistant_name)
        self.encoding = encoding

    def parse(self, file_path: str) -> List[ChatRecord]:
        """解析微信聊天记录文件。

        Args:
            file_path: 文件路径

        Returns:
            聊天记录列表
        """
        abs_path = self._validate_file(file_path)
        ext = os.path.splitext(abs_path)[1].lower()

        with open(abs_path, "r", encoding=self.encoding, errors="replace") as f:
            content = f.read()

        if ext in (".html", ".htm"):
            return self._parse_html(content)
        else:
            return self._parse_csv(content)

    def parse_content(self, content: str) -> List[ChatRecord]:
        """解析聊天记录内容。

        Args:
            content: 聊天记录文本

        Returns:
            聊天记录列表
        """
        # 尝试检测格式
        if "<html" in content.lower() or "<table" in content.lower():
            return self._parse_html(content)
        else:
            return self._parse_csv(content)

    def _parse_csv(self, content: str) -> List[ChatRecord]:
        """解析CSV格式的微信聊天记录。

        微信CSV格式通常包含列：发送者、时间、内容

        Args:
            content: CSV文本内容

        Returns:
            聊天记录列表
        """
        records: List[ChatRecord] = []

        # 尝试不同的CSV方言
        for dialect in [None, "excel", "unix"]:
            try:
                reader = csv.reader(StringIO(content), dialect=dialect)
                rows = list(reader)
                if len(rows) < 2:
                    continue

                # 检测表头
                header = [col.strip().lower() for col in rows[0]]

                # 查找关键列
                sender_col = self._find_column(header, ["发送者", "sender", "昵称", "name"])
                time_col = self._find_column(header, ["时间", "time", "日期", "date"])
                content_col = self._find_column(header, ["内容", "content", "消息", "message"])

                if content_col is None:
                    # 尝试按位置猜测
                    if len(rows[0]) >= 3:
                        sender_col = 0
                        time_col = 1
                        content_col = 2
                    else:
                        continue

                for row in rows[1:]:
                    if len(row) <= max(sender_col, time_col, content_col):
                        continue

                    sender = row[sender_col].strip() if sender_col is not None else ""
                    timestamp = row[time_col].strip() if time_col is not None else ""
                    msg_content = row[content_col].strip() if content_col is not None else ""

                    if not msg_content:
                        continue

                    # 跳过系统消息
                    if self._is_system_message(msg_content):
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

            except (csv.Error, IndexError):
                continue

        self.log_info(f"微信CSV解析完成: {len(records)}条记录")
        return records

    def _parse_html(self, content: str) -> List[ChatRecord]:
        """解析HTML格式的微信聊天记录。

        使用正则表达式从HTML中提取消息，避免依赖外部HTML解析库。

        Args:
            content: HTML文本内容

        Returns:
            聊天记录列表
        """
        records: List[ChatRecord] = []

        # 去除HTML标签中的多余属性，简化解析
        # 匹配常见的微信聊天记录HTML结构
        # 格式1: <div class="msg"><span class="sender">名称</span><span class="content">内容</span></div>
        pattern1 = re.compile(
            r'<(?:div|p)[^>]*class="[^"]*(?:msg|message|chat)[^"]*"[^>]*>'
            r'[^<]*<[^>]*class="[^"]*(?:sender|name|nickname|user)[^"]*"[^>]*>'
            r'([^<]+)</[^>]+>'
            r'[^<]*<[^>]*class="[^"]*(?:content|text|body|msg-body)[^"]*"[^>]*>'
            r'(.*?)</(?:div|p|span)>',
            re.DOTALL,
        )

        # 格式2: 表格格式
        pattern2 = re.compile(
            r'<tr[^>]*>\s*<td[^>]*>([^<]+)</td>\s*<td[^>]*>([^<]*)</td>\s*<td[^>]*>(.*?)</td>\s*</tr>',
            re.DOTALL,
        )

        # 格式3: 简单div格式
        pattern3 = re.compile(
            r'<div[^>]*>(\d{4}[-/]\d{1,2}[-/]\d{1,2}\s+\d{1,2}:\d{2}(?::\d{2})?)</div>'
            r'\s*<div[^>]*class="[^"]*(?:sender|name)[^"]*"[^>]*>([^<]+)</div>'
            r'\s*<div[^>]*class="[^"]*(?:content|text|body)[^"]*"[^>]*>(.*?)</div>',
            re.DOTALL,
        )

        for pattern in [pattern1, pattern2, pattern3]:
            matches = pattern.findall(content)
            if matches:
                for match in matches:
                    if len(match) == 3:
                        sender_or_time, time_or_content, msg = match
                    elif len(match) == 2:
                        sender_or_time, msg = match
                        time_or_content = ""
                    else:
                        continue

                    # 判断第一个字段是时间还是发送者
                    if re.match(r'\d{4}[-/]\d{1,2}[-/]\d{1,2}', sender_or_time.strip()):
                        timestamp = sender_or_time.strip()
                        sender = time_or_content.strip()
                    else:
                        sender = sender_or_time.strip()
                        timestamp = time_or_content.strip()

                    # 清理HTML标签
                    msg_clean = re.sub(r'<[^>]+>', '', msg).strip()
                    msg_clean = html.unescape(msg_clean)

                    if not msg_clean or self._is_system_message(msg_clean):
                        continue

                    role = self._determine_role(sender)
                    records.append(ChatRecord(
                        role=role,
                        content=self._clean_content(msg_clean),
                        timestamp=timestamp,
                        sender_name=sender,
                    ))

                if records:
                    break

        self.log_info(f"微信HTML解析完成: {len(records)}条记录")
        return records

    def _find_column(
        self, header: List[str], keywords: List[str]
    ) -> Optional[int]:
        """在表头中查找包含关键词的列索引。

        Args:
            header: 表头列表
            keywords: 关键词列表

        Returns:
            列索引，未找到返回None
        """
        for i, col in enumerate(header):
            for kw in keywords:
                if kw in col:
                    return i
        return None

    def _is_system_message(self, content: str) -> bool:
        """判断是否为系统消息。

        Args:
            content: 消息内容

        Returns:
            是否为系统消息
        """
        system_keywords = [
            "以下是新消息", "你已添加了", "已撤回一条消息",
            "拍了拍", "红包", "转账", "系统消息",
            "---", "以上是新消息",
        ]
        return any(kw in content for kw in system_keywords)
