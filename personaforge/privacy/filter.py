"""
PII隐私信息过滤引擎

提供聊天记录中隐私信息的检测和过滤功能。
"""

import re
from dataclasses import dataclass, field
from typing import Dict, List, Optional, Tuple

from ..utils.logger import LoggerMixin
from .rules import PrivacyRule, PrivacyRules, BUILTIN_RULES


@dataclass
class FilterResult:
    """单条过滤结果。

    Attributes:
        rule_name: 匹配的规则名称
        category: 规则类别
        original: 原始文本
        replacement: 替换后文本
        position: 在原文中的位置 (start, end)
    """

    rule_name: str
    category: str
    original: str
    replacement: str
    position: Tuple[int, int] = (0, 0)


@dataclass
class FilterReport:
    """过滤报告。

    Attributes:
        total_messages: 处理的消息总数
        filtered_messages: 被过滤的消息数
        total_detections: 总检测次数
        detections_by_category: 按类别统计的检测次数
        details: 详细过滤结果列表
    """

    total_messages: int = 0
    filtered_messages: int = 0
    total_detections: int = 0
    detections_by_category: Dict[str, int] = field(default_factory=dict)
    details: List[FilterResult] = field(default_factory=list)

    def add_detection(self, result: FilterResult) -> None:
        """添加一条检测结果。

        Args:
            result: 过滤结果
        """
        self.total_detections += 1
        self.detections_by_category[result.category] = (
            self.detections_by_category.get(result.category, 0) + 1
        )
        self.details.append(result)

    def summary(self) -> str:
        """生成过滤报告摘要。

        Returns:
            报告摘要文本
        """
        lines = [
            "=" * 50,
            "隐私信息过滤报告",
            "=" * 50,
            f"处理消息数: {self.total_messages}",
            f"被过滤消息数: {self.filtered_messages}",
            f"总检测次数: {self.total_detections}",
            "",
            "按类别统计:",
        ]
        for category, count in self.detections_by_category.items():
            lines.append(f"  - {category}: {count}次")
        lines.append("=" * 50)
        return "\n".join(lines)


class PrivacyFilter(LoggerMixin):
    """隐私信息过滤器，支持正则表达式和关键词双重过滤。"""

    def __init__(
        self,
        rules: Optional[PrivacyRules] = None,
        strict_mode: bool = False,
        custom_keywords: Optional[List[str]] = None,
    ):
        """初始化隐私过滤器。

        Args:
            rules: 隐私规则集，为None则使用内置规则
            strict_mode: 严格模式，启用所有规则
            custom_keywords: 自定义关键词列表
        """
        self._rules = rules or BUILTIN_RULES
        self.strict_mode = strict_mode
        self._custom_keywords: List[str] = custom_keywords or []
        self._keyword_pattern: Optional[re.Pattern] = None
        self._compile_keywords()

    def _compile_keywords(self) -> None:
        """编译关键词正则表达式。"""
        if self._custom_keywords:
            escaped = [re.escape(kw) for kw in self._custom_keywords if kw.strip()]
            if escaped:
                pattern = "|".join(escaped)
                self._keyword_pattern = re.compile(pattern, re.IGNORECASE)
            else:
                self._keyword_pattern = None
        else:
            self._keyword_pattern = None

    def add_keyword(self, keyword: str) -> None:
        """添加自定义关键词。

        Args:
            keyword: 关键词
        """
        if keyword and keyword not in self._custom_keywords:
            self._custom_keywords.append(keyword)
            self._compile_keywords()

    def add_keywords(self, keywords: List[str]) -> None:
        """批量添加自定义关键词。

        Args:
            keywords: 关键词列表
        """
        for kw in keywords:
            if kw and kw not in self._custom_keywords:
                self._custom_keywords.append(kw)
        self._compile_keywords()

    def detect(self, text: str) -> List[FilterResult]:
        """检测文本中的隐私信息。

        Args:
            text: 待检测文本

        Returns:
            检测结果列表
        """
        results: List[FilterResult] = []
        enabled_rules = self._rules.get_enabled_rules()

        for rule in enabled_rules:
            # 严格模式下启用所有规则
            if self.strict_mode:
                rule.enabled = True

            for match in rule.compiled_pattern.finditer(text):
                results.append(FilterResult(
                    rule_name=rule.name,
                    category=rule.category,
                    original=match.group(),
                    replacement=rule.replacement,
                    position=(match.start(), match.end()),
                ))

        # 关键词检测
        if self._keyword_pattern:
            for match in self._keyword_pattern.finditer(text):
                results.append(FilterResult(
                    rule_name="custom_keyword",
                    category="keyword",
                    original=match.group(),
                    replacement="[已过滤]",
                    position=(match.start(), match.end()),
                ))

        # 按位置排序，避免重叠替换
        results.sort(key=lambda r: r.position[0])

        # 去除位置重叠的检测结果（保留优先匹配的）
        deduped: List[FilterResult] = []
        last_end = -1
        for r in results:
            start, end = r.position
            if start >= last_end:
                deduped.append(r)
                last_end = end
        return deduped

    def filter_text(self, text: str) -> Tuple[str, List[FilterResult]]:
        """过滤文本中的隐私信息。

        Args:
            text: 待过滤文本

        Returns:
            (过滤后文本, 过滤结果列表)
        """
        detections = self.detect(text)
        if not detections:
            return text, []

        # 从后往前替换，避免位置偏移
        result_text = text
        for detection in reversed(detections):
            start, end = detection.position
            result_text = result_text[:start] + detection.replacement + result_text[end:]

        return result_text, detections

    def filter_messages(
        self, messages: List[Dict[str, str]]
    ) -> Tuple[List[Dict[str, str]], FilterReport]:
        """批量过滤消息列表。

        Args:
            messages: 消息列表，每条包含role和content

        Returns:
            (过滤后消息列表, 过滤报告)
        """
        report = FilterReport(total_messages=len(messages))
        filtered_messages: List[Dict[str, str]] = []

        for msg in messages:
            content = msg.get("content", "")
            filtered_content, detections = self.filter_text(content)

            if detections:
                report.filtered_messages += 1
                for d in detections:
                    report.add_detection(d)

            filtered_messages.append({
                "role": msg.get("role", "user"),
                "content": filtered_content,
                "timestamp": msg.get("timestamp", ""),
            })

        self.log_info(
            f"隐私过滤完成: {report.total_messages}条消息, "
            f"{report.filtered_messages}条被过滤, "
            f"{report.total_detections}次检测"
        )
        return filtered_messages, report

    def scan_text(self, text: str) -> bool:
        """检查文本是否包含隐私信息。

        Args:
            text: 待检查文本

        Returns:
            是否包含隐私信息
        """
        return len(self.detect(text)) > 0

    def get_statistics(self, messages: List[Dict[str, str]]) -> Dict[str, int]:
        """获取消息列表的隐私信息统计。

        Args:
            messages: 消息列表

        Returns:
            统计字典
        """
        stats: Dict[str, int] = {}
        total = 0
        for msg in messages:
            detections = self.detect(msg.get("content", ""))
            total += len(detections)
            for d in detections:
                cat = d.category
                stats[cat] = stats.get(cat, 0) + 1
        stats["total"] = total
        stats["messages_with_pii"] = sum(
            1 for msg in messages if self.detect(msg.get("content", ""))
        )
        return stats
