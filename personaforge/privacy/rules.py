"""
内置隐私过滤规则

定义各类隐私信息的检测规则，包括正则表达式和关键词列表。
"""

import re
from dataclasses import dataclass, field
from typing import List, Pattern


@dataclass
class PrivacyRule:
    """单条隐私过滤规则。

    Attributes:
        name: 规则名称
        category: 规则类别（phone/email/id_card/bank_card/address/keyword）
        pattern: 正则表达式模式
        description: 规则描述
        replacement: 替换文本
        enabled: 是否启用
    """

    name: str
    category: str
    pattern: str
    description: str = ""
    replacement: str = "[已过滤]"
    enabled: bool = True

    @property
    def compiled_pattern(self) -> Pattern:
        """获取编译后的正则表达式。

        Returns:
            编译后的正则对象
        """
        return re.compile(self.pattern, re.IGNORECASE | re.DOTALL)


@dataclass
class PrivacyRules:
    """隐私过滤规则集合。

    Attributes:
        rules: 规则列表
        custom_keywords: 自定义关键词列表
    """

    rules: List[PrivacyRule] = field(default_factory=list)
    custom_keywords: List[str] = field(default_factory=list)

    def add_rule(self, rule: PrivacyRule) -> None:
        """添加规则。

        Args:
            rule: 隐私过滤规则
        """
        self.rules.append(rule)

    def add_keyword(self, keyword: str) -> None:
        """添加自定义关键词。

        Args:
            keyword: 关键词
        """
        if keyword and keyword not in self.custom_keywords:
            self.custom_keywords.append(keyword)

    def get_enabled_rules(self) -> List[PrivacyRule]:
        """获取所有已启用的规则。

        Returns:
            已启用的规则列表
        """
        return [r for r in self.rules if r.enabled]

    def get_rules_by_category(self, category: str) -> List[PrivacyRule]:
        """按类别获取规则。

        Args:
            category: 规则类别

        Returns:
            匹配类别的规则列表
        """
        return [r for r in self.rules if r.category == category and r.enabled]


# ==================== 内置规则 ====================

BUILTIN_RULES = PrivacyRules()

# 手机号检测 - 中国大陆手机号
BUILTIN_RULES.add_rule(PrivacyRule(
    name="cn_mobile_phone",
    category="phone",
    pattern=r"(?<!\d)1[3-9]\d{9}(?!\d)",
    description="中国大陆手机号",
    replacement="[手机号]",
))

# 手机号检测 - 带分隔符格式
BUILTIN_RULES.add_rule(PrivacyRule(
    name="cn_mobile_phone_formatted",
    category="phone",
    pattern=r"(?<!\d)1[3-9]\d[\s-]?\d{4}[\s-]?\d{4}(?!\d)",
    description="带分隔符的中国大陆手机号",
    replacement="[手机号]",
))

# 固定电话
BUILTIN_RULES.add_rule(PrivacyRule(
    name="cn_landline",
    category="phone",
    pattern=r"(?<!\d)0\d{2,3}[-]?\d{7,8}(?!\d)",
    description="中国固定电话",
    replacement="[电话号码]",
))

# 邮箱地址
BUILTIN_RULES.add_rule(PrivacyRule(
    name="email",
    category="email",
    pattern=r"[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}",
    description="电子邮箱地址",
    replacement="[邮箱]",
))

# 身份证号 - 18位
BUILTIN_RULES.add_rule(PrivacyRule(
    name="cn_id_card_18",
    category="id_card",
    pattern=r"(?<!\d)[1-9]\d{5}(?:19|20)\d{2}(?:0[1-9]|1[0-2])(?:0[1-9]|[12]\d|3[01])\d{3}[\dXx](?!\d)",
    description="中国18位身份证号",
    replacement="[身份证号]",
))

# 身份证号 - 15位
BUILTIN_RULES.add_rule(PrivacyRule(
    name="cn_id_card_15",
    category="id_card",
    pattern=r"(?<!\d)[1-9]\d{5}\d{2}(?:0[1-9]|1[0-2])(?:0[1-9]|[12]\d|3[01])\d{3}(?!\d)",
    description="中国15位身份证号",
    replacement="[身份证号]",
))

# 银行卡号 - 16-19位
BUILTIN_RULES.add_rule(PrivacyRule(
    name="bank_card",
    category="bank_card",
    pattern=r"(?<!\d)[3-6]\d{15,18}(?!\d)",
    description="银行卡号",
    replacement="[银行卡号]",
))

# IPv4地址
BUILTIN_RULES.add_rule(PrivacyRule(
    name="ipv4",
    category="address",
    pattern=r"(?<!\d)(?:(?:25[0-5]|2[0-4]\d|[01]?\d\d?)\.){3}(?:25[0-5]|2[0-4]\d|[01]?\d\d?)(?!\d)",
    description="IPv4地址",
    replacement="[IP地址]",
))

# 中国地址信息（省市区格式）
BUILTIN_RULES.add_rule(PrivacyRule(
    name="cn_address",
    category="address",
    pattern=r"(?:北京|天津|上海|重庆|河北|山西|辽宁|吉林|黑龙江|江苏|浙江|安徽|福建|江西|山东|河南|湖北|湖南|广东|海南|四川|贵州|云南|陕西|甘肃|青海|台湾|内蒙古|广西|西藏|宁夏|新疆|香港|澳门)(?:省|市|自治区|特别行政区)?(?:[^\s]{2,10}(?:区|县|市|镇|乡|村|街道|路|号|栋|楼|室|层|幢|座|单元))",
    description="中国地址信息",
    replacement="[地址]",
))

# 邮政编码
BUILTIN_RULES.add_rule(PrivacyRule(
    name="cn_postal_code",
    category="address",
    pattern=r"(?<!\d)[1-9]\d{5}(?!\d)",
    description="中国邮政编码",
    replacement="[邮编]",
))

# QQ号
BUILTIN_RULES.add_rule(PrivacyRule(
    name="qq_number",
    category="phone",
    pattern=r"(?<!\d)[1-9]\d{5,10}(?!\d)",
    description="QQ号码",
    replacement="[QQ号]",
    enabled=False,  # 默认关闭，避免误判
))

# 微信号
BUILTIN_RULES.add_rule(PrivacyRule(
    name="wechat_id",
    category="phone",
    pattern=r"(?:微信[号：:]\s*)([a-zA-Z][a-zA-Z0-9_-]{5,19})",
    description="微信号",
    replacement="[微信号]",
))

# URL链接
BUILTIN_RULES.add_rule(PrivacyRule(
    name="url",
    category="address",
    pattern=r"https?://[^\s<>\"']+(?<![.,;:!?])",
    description="URL链接",
    replacement="[链接]",
    enabled=False,  # 默认关闭
))
