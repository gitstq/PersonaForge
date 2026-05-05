"""
OpenAI兼容接口后端

支持OpenAI API及兼容接口（如Azure OpenAI、本地代理等）。
"""

import json
from typing import Any, Dict, Generator, List, Optional

from .base import ChatMessage, ChatResponse, LLMBackend


class OpenAIBackend(LLMBackend):
    """OpenAI API后端，支持自定义base_url用于兼容接口。"""

    def __init__(
        self,
        api_key: str = "",
        base_url: str = "https://api.openai.com/v1",
        model: str = "gpt-3.5-turbo",
        temperature: float = 0.7,
        max_tokens: int = 2048,
        timeout: int = 60,
        max_retries: int = 3,
        retry_delay: float = 1.0,
    ):
        """初始化OpenAI后端。

        Args:
            api_key: OpenAI API密钥
            base_url: API基础URL（支持自定义）
            model: 模型名称
            temperature: 温度参数
            max_tokens: 最大token数
            timeout: 请求超时时间
            max_retries: 最大重试次数
            retry_delay: 重试延迟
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

    def _make_request(self, payload: Dict[str, Any]) -> Dict[str, Any]:
        """发送HTTP请求到OpenAI API。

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

            parsed = urlparse(f"{self.base_url}/chat/completions")
            headers = {
                "Content-Type": "application/json",
                "Authorization": f"Bearer {self.api_key}",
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

            path = parsed.path or "/v1/chat/completions"
            if parsed.query:
                path = f"{path}?{parsed.query}"

            conn.request("POST", path, body, headers)
            response = conn.getresponse()
            response_data = response.read().decode("utf-8")

            if response.status != 200:
                error_info = json.loads(response_data) if response_data else {}
                error_msg = error_info.get("error", {}).get("message", response_data)
                raise RuntimeError(f"OpenAI API错误 ({response.status}): {error_msg}")

            conn.close()
            return json.loads(response_data)

        except ImportError:
            # 回退到使用httpx
            return self._make_request_httpx(payload)
        except (ConnectionError, OSError) as e:
            raise ConnectionError(f"无法连接到OpenAI API: {e}")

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
                "需要httpx库来调用OpenAI API。请运行: pip install httpx"
            )

        url = f"{self.base_url}/chat/completions"
        headers = {
            "Content-Type": "application/json",
            "Authorization": f"Bearer {self.api_key}",
        }

        response = httpx.post(
            url,
            json=payload,
            headers=headers,
            timeout=self.timeout,
        )
        response.raise_for_status()
        return response.json()

    def chat(
        self,
        messages: List[ChatMessage],
        system_prompt: str = "",
        temperature: Optional[float] = None,
        max_tokens: Optional[int] = None,
    ) -> ChatResponse:
        """发送聊天请求到OpenAI API。

        Args:
            messages: 消息列表
            system_prompt: 系统提示词
            temperature: 温度参数
            max_tokens: 最大token数

        Returns:
            聊天响应
        """
        api_messages = self._build_messages(messages, system_prompt)
        payload = {
            "model": self.model,
            "messages": api_messages,
            "temperature": temperature if temperature is not None else self.temperature,
            "max_tokens": max_tokens if max_tokens is not None else self.max_tokens,
        }

        self.log_debug(f"OpenAI请求: model={self.model}, messages={len(api_messages)}")

        def do_request():
            return self._make_request(payload)

        result = self._retry_request(do_request)

        # 解析响应
        choice = result.get("choices", [{}])[0]
        message = choice.get("message", {})
        usage = result.get("usage", {})

        return ChatResponse(
            content=message.get("content", ""),
            model=result.get("model", self.model),
            usage={
                "prompt_tokens": usage.get("prompt_tokens", 0),
                "completion_tokens": usage.get("completion_tokens", 0),
                "total_tokens": usage.get("total_tokens", 0),
            },
            finish_reason=choice.get("finish_reason", ""),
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
            # 回退到非流式
            response = self.chat(messages, system_prompt, temperature, max_tokens)
            yield response.content
            return

        api_messages = self._build_messages(messages, system_prompt)
        payload = {
            "model": self.model,
            "messages": api_messages,
            "temperature": temperature if temperature is not None else self.temperature,
            "max_tokens": max_tokens if max_tokens is not None else self.max_tokens,
            "stream": True,
        }

        url = f"{self.base_url}/chat/completions"
        headers = {
            "Content-Type": "application/json",
            "Authorization": f"Bearer {self.api_key}",
        }

        try:
            with httpx.stream("POST", url, json=payload, headers=headers, timeout=self.timeout) as response:
                response.raise_for_status()
                for line in response.iter_lines():
                    if not line or not line.startswith("data: "):
                        continue
                    data_str = line[6:]
                    if data_str.strip() == "[DONE]":
                        break
                    try:
                        data = json.loads(data_str)
                        delta = data.get("choices", [{}])[0].get("delta", {})
                        content = delta.get("content", "")
                        if content:
                            yield content
                    except json.JSONDecodeError:
                        continue
        except Exception as e:
            self.log_error(f"流式请求失败: {e}")
            raise

    def validate_config(self) -> bool:
        """验证OpenAI配置。

        Returns:
            配置是否有效
        """
        return bool(self.api_key and self.model and self.base_url)
