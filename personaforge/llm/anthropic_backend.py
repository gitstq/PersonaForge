"""
Anthropic接口后端

支持Anthropic Claude系列模型。
"""

import json
from typing import Any, Dict, Generator, List, Optional

from .base import ChatMessage, ChatResponse, LLMBackend


class AnthropicBackend(LLMBackend):
    """Anthropic Claude API后端。"""

    def __init__(
        self,
        api_key: str = "",
        model: str = "claude-3-sonnet-20240229",
        temperature: float = 0.7,
        max_tokens: int = 2048,
        timeout: int = 60,
        max_retries: int = 3,
        retry_delay: float = 1.0,
        base_url: str = "https://api.anthropic.com",
    ):
        """初始化Anthropic后端。

        Args:
            api_key: Anthropic API密钥
            model: 模型名称
            temperature: 温度参数
            max_tokens: 最大token数
            timeout: 请求超时时间
            max_retries: 最大重试次数
            retry_delay: 重试延迟
            base_url: API基础URL
        """
        super().__init__(
            api_key=api_key,
            model=model,
            temperature=temperature,
            max_tokens=max_tokens,
            timeout=timeout,
            max_retries=max_retries,
            retry_delay=retry_delay,
        )
        self.base_url = base_url.rstrip("/")
        self.api_version = "2023-06-01"

    def _make_request(self, payload: Dict[str, Any]) -> Dict[str, Any]:
        """发送HTTP请求到Anthropic API。

        Args:
            payload: 请求体

        Returns:
            API响应字典

        Raises:
            ConnectionError: 网络连接失败
            RuntimeError: API返回错误
        """
        try:
            import http.client
            from urllib.parse import urlparse

            parsed = urlparse(f"{self.base_url}/v1/messages")
            headers = {
                "Content-Type": "application/json",
                "x-api-key": self.api_key,
                "anthropic-version": self.api_version,
            }
            body = json.dumps(payload, ensure_ascii=False).encode("utf-8")

            if parsed.scheme == "https":
                conn = http.client.HTTPSConnection(
                    parsed.hostname, parsed.port or 443, timeout=self.timeout
                )
            else:
                conn = http.client.HTTPConnection(
                    parsed.hostname, parsed.port or 80, timeout=self.timeout
                )

            path = parsed.path or "/v1/messages"
            conn.request("POST", path, body, headers)
            response = conn.getresponse()
            response_data = response.read().decode("utf-8")

            if response.status != 200:
                error_info = json.loads(response_data) if response_data else {}
                error_msg = error_info.get("error", {}).get("message", response_data)
                raise RuntimeError(f"Anthropic API错误 ({response.status}): {error_msg}")

            conn.close()
            return json.loads(response_data)

        except ImportError:
            return self._make_request_httpx(payload)
        except (ConnectionError, OSError) as e:
            raise ConnectionError(f"无法连接到Anthropic API: {e}")

    def _make_request_httpx(self, payload: Dict[str, Any]) -> Dict[str, Any]:
        """使用httpx发送请求（备用方案）。

        Args:
            payload: 请求体

        Returns:
            API响应字典
        """
        try:
            import httpx
        except ImportError:
            raise ImportError(
                "需要httpx库来调用Anthropic API。请运行: pip install httpx"
            )

        url = f"{self.base_url}/v1/messages"
        headers = {
            "Content-Type": "application/json",
            "x-api-key": self.api_key,
            "anthropic-version": self.api_version,
        }

        response = httpx.post(
            url,
            json=payload,
            headers=headers,
            timeout=self.timeout,
        )
        response.raise_for_status()
        return response.json()

    def _convert_messages(
        self,
        messages: List[ChatMessage],
        system_prompt: str = "",
    ) -> tuple:
        """将消息转换为Anthropic API格式。

        Anthropic API要求system作为独立参数，消息中只有user和assistant。

        Args:
            messages: 消息列表
            system_prompt: 系统提示词

        Returns:
            (system, api_messages) 元组
        """
        system = system_prompt
        api_messages = []

        for msg in messages:
            if msg.role == "system":
                system = msg.content
            else:
                api_messages.append({"role": msg.role, "content": msg.content})

        return system, api_messages

    def chat(
        self,
        messages: List[ChatMessage],
        system_prompt: str = "",
        temperature: Optional[float] = None,
        max_tokens: Optional[int] = None,
    ) -> ChatResponse:
        """发送聊天请求到Anthropic API。

        Args:
            messages: 消息列表
            system_prompt: 系统提示词
            temperature: 温度参数
            max_tokens: 最大token数

        Returns:
            聊天响应
        """
        system, api_messages = self._convert_messages(messages, system_prompt)

        payload: Dict[str, Any] = {
            "model": self.model,
            "messages": api_messages,
            "max_tokens": max_tokens if max_tokens is not None else self.max_tokens,
        }
        if system:
            payload["system"] = system
        if temperature is not None:
            payload["temperature"] = temperature

        self.log_debug(f"Anthropic请求: model={self.model}, messages={len(api_messages)}")

        def do_request():
            return self._make_request(payload)

        result = self._retry_request(do_request)

        # 解析响应
        content_blocks = result.get("content", [])
        text_content = ""
        for block in content_blocks:
            if block.get("type") == "text":
                text_content += block.get("text", "")

        usage = result.get("usage", {})

        return ChatResponse(
            content=text_content,
            model=result.get("model", self.model),
            usage={
                "input_tokens": usage.get("input_tokens", 0),
                "output_tokens": usage.get("output_tokens", 0),
                "total_tokens": usage.get("input_tokens", 0) + usage.get("output_tokens", 0),
            },
            finish_reason=result.get("stop_reason", ""),
            raw_response=result,
        )

    def chat_stream(
        self,
        messages: List[ChatMessage],
        system_prompt: str = "",
        temperature: Optional[float] = None,
        max_tokens: Optional[int] = None,
    ) -> Generator[str, None, None]:
        """流式聊天请求。

        Args:
            messages: 消息列表
            system_prompt: 系统提示词
            temperature: 温度参数
            max_tokens: 最大token数

        Yields:
            文本片段
        """
        try:
            import httpx
        except ImportError:
            response = self.chat(messages, system_prompt, temperature, max_tokens)
            yield response.content
            return

        system, api_messages = self._convert_messages(messages, system_prompt)

        payload: Dict[str, Any] = {
            "model": self.model,
            "messages": api_messages,
            "max_tokens": max_tokens if max_tokens is not None else self.max_tokens,
            "stream": True,
        }
        if system:
            payload["system"] = system
        if temperature is not None:
            payload["temperature"] = temperature

        url = f"{self.base_url}/v1/messages"
        headers = {
            "Content-Type": "application/json",
            "x-api-key": self.api_key,
            "anthropic-version": self.api_version,
        }

        try:
            with httpx.stream("POST", url, json=payload, headers=headers, timeout=self.timeout) as response:
                response.raise_for_status()
                for line in response.iter_lines():
                    if not line or not line.startswith("data: "):
                        continue
                    data_str = line[6:]
                    try:
                        data = json.loads(data_str)
                        event_type = data.get("type", "")
                        if event_type == "content_block_delta":
                            delta = data.get("delta", {})
                            if delta.get("type") == "text_delta":
                                text = delta.get("text", "")
                                if text:
                                    yield text
                    except json.JSONDecodeError:
                        continue
        except Exception as e:
            self.log_error(f"流式请求失败: {e}")
            raise

    def validate_config(self) -> bool:
        """验证Anthropic配置。

        Returns:
            配置是否有效
        """
        return bool(self.api_key and self.model)
