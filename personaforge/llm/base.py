"""
LLM后端基类

定义所有LLM后端的统一接口。
"""

import json
import time
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import Any, Dict, Generator, List, Optional

from ..utils.logger import LoggerMixin


@dataclass
class ChatMessage:
    """聊天消息。

    Attributes:
        role: 角色（system/user/assistant）
        content: 消息内容
    """

    role: str
    content: str

    def to_dict(self) -> Dict[str, str]:
        """转换为字典格式。

        Returns:
            包含role和content的字典
        """
        return {"role": self.role, "content": self.content}

    @classmethod
    def from_dict(cls, data: Dict[str, str]) -> "ChatMessage":
        """从字典创建消息。

        Args:
            data: 包含role和content的字典

        Returns:
            ChatMessage实例
        """
        return cls(role=data["role"], content=data["content"])


@dataclass
class ChatResponse:
    """LLM响应。

    Attributes:
        content: 响应内容
        model: 使用的模型名称
        usage: token使用情况
        finish_reason: 结束原因
        raw_response: 原始响应数据
    """

    content: str
    model: str = ""
    usage: Dict[str, int] = field(default_factory=dict)
    finish_reason: str = ""
    raw_response: Dict[str, Any] = field(default_factory=dict)


class LLMBackend(ABC, LoggerMixin):
    """LLM后端抽象基类，定义统一的聊天接口。"""

    def __init__(
        self,
        api_key: str = "",
        model: str = "",
        temperature: float = 0.7,
        max_tokens: int = 2048,
        timeout: int = 60,
        max_retries: int = 3,
        retry_delay: float = 1.0,
    ):
        """初始化LLM后端。

        Args:
            api_key: API密钥
            model: 模型名称
            temperature: 温度参数
            max_tokens: 最大token数
            timeout: 请求超时时间（秒）
            max_retries: 最大重试次数
            retry_delay: 重试延迟（秒）
        """
        self.api_key = api_key
        self.model = model
        self.temperature = temperature
        self.max_tokens = max_tokens
        self.timeout = timeout
        self.max_retries = max_retries
        self.retry_delay = retry_delay

    @abstractmethod
    def chat(
        self,
        messages: List[ChatMessage],
        system_prompt: str = "",
        temperature: Optional[float] = None,
        max_tokens: Optional[int] = None,
    ) -> ChatResponse:
        """发送聊天请求。

        Args:
            messages: 消息列表
            system_prompt: 系统提示词
            temperature: 温度参数（覆盖默认值）
            max_tokens: 最大token数（覆盖默认值）

        Returns:
            聊天响应
        """
        ...

    def chat_stream(
        self,
        messages: List[ChatMessage],
        system_prompt: str = "",
        temperature: Optional[float] = None,
        max_tokens: Optional[int] = None,
    ) -> Generator[str, None, None]:
        """流式聊天请求，逐步返回内容。

        Args:
            messages: 消息列表
            system_prompt: 系统提示词
            temperature: 温度参数
            max_tokens: 最大token数

        Yields:
            逐步返回的文本片段
        """
        # 默认实现：非流式返回全部内容
        response = self.chat(messages, system_prompt, temperature, max_tokens)
        yield response.content

    def _build_messages(
        self,
        messages: List[ChatMessage],
        system_prompt: str = "",
    ) -> List[Dict[str, str]]:
        """构建发送给API的消息列表。

        Args:
            messages: ChatMessage列表
            system_prompt: 系统提示词

        Returns:
            消息字典列表
        """
        result = []
        if system_prompt:
            result.append({"role": "system", "content": system_prompt})
        for msg in messages:
            result.append(msg.to_dict())
        return result

    def _retry_request(self, request_func, *args, **kwargs) -> Any:
        """带重试的请求执行。

        Args:
            request_func: 请求函数
            *args: 位置参数
            **kwargs: 关键字参数

        Returns:
            请求结果

        Raises:
            Exception: 重试耗尽后抛出最后的异常
        """
        last_error = None
        for attempt in range(self.max_retries):
            try:
                return request_func(*args, **kwargs)
            except Exception as e:
                last_error = e
                self.log_warning(
                    f"请求失败 (尝试 {attempt + 1}/{self.max_retries}): {e}"
                )
                if attempt < self.max_retries - 1:
                    time.sleep(self.retry_delay * (attempt + 1))
        raise last_error  # type: ignore

    def validate_config(self) -> bool:
        """验证后端配置是否完整。

        Returns:
            配置是否有效
        """
        return bool(self.model)

    @property
    def backend_name(self) -> str:
        """获取后端名称。"""
        return self.__class__.__name__.replace("Backend", "").lower()
