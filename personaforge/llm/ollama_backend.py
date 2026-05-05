"""
Ollama本地模型后端

支持通过Ollama运行的本地大语言模型。
"""

import json
from typing import Any, Dict, Generator, List, Optional

from .base import ChatMessage, ChatResponse, LLMBackend


class OllamaBackend(LLMBackend):
    """Ollama本地模型后端。"""

    def __init__(
        self,
        base_url: str = "http://localhost:11434",
        model: str = "llama3",
        temperature: float = 0.7,
        max_tokens: int = 2048,
        timeout: int = 120,
        max_retries: int = 3,
        retry_delay: float = 2.0,
    ):
        """初始化Ollama后端。

        Args:
            base_url: Ollama服务地址
            model: 模型名称
            temperature: 温度参数
            max_tokens: 最大token数
            timeout: 请求超时时间（本地模型通常需要更长时间）
            max_retries: 最大重试次数
            retry_delay: 重试延迟
        """
        super().__init__(
            model=model,
            temperature=temperature,
            max_tokens=max_tokens,
            timeout=timeout,
            max_retries=max_retries,
            retry_delay=retry_delay,
        )
        self.base_url = base_url.rstrip("/")

    def _make_request(self, payload: Dict[str, Any]) -> Dict[str, Any]:
        """发送HTTP请求到Ollama API。

        Args:
            payload: 请求体

        Returns:
            API响应字典

        Raises:
            ConnectionError: 无法连接到Ollama服务
            RuntimeError: Ollama返回错误
        """
        try:
            import http.client
            from urllib.parse import urlparse

            parsed = urlparse(f"{self.base_url}/api/chat")
            headers = {"Content-Type": "application/json"}
            body = json.dumps(payload, ensure_ascii=False).encode("utf-8")

            if parsed.scheme == "https":
                conn = http.client.HTTPSConnection(
                    parsed.hostname, parsed.port or 443, timeout=self.timeout
                )
            else:
                conn = http.client.HTTPConnection(
                    parsed.hostname, parsed.port or 80, timeout=self.timeout
                )

            path = parsed.path or "/api/chat"
            conn.request("POST", path, body, headers)
            response = conn.getresponse()
            response_data = response.read().decode("utf-8")

            if response.status != 200:
                error_info = json.loads(response_data) if response_data else {}
                error_msg = error_info.get("error", response_data)
                raise RuntimeError(f"Ollama API错误 ({response.status}): {error_msg}")

            conn.close()
            return json.loads(response_data)

        except ImportError:
            return self._make_request_httpx(payload)
        except (ConnectionError, OSError) as e:
            raise ConnectionError(
                f"无法连接到Ollama服务 ({self.base_url}): {e}。"
                f"请确保Ollama正在运行。"
            )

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
                "需要httpx库来调用Ollama API。请运行: pip install httpx"
            )

        url = f"{self.base_url}/api/chat"
        headers = {"Content-Type": "application/json"}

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
    ) -> List[Dict[str, str]]:
        """将消息转换为Ollama API格式。

        Args:
            messages: 消息列表
            system_prompt: 系统提示词

        Returns:
            Ollama格式的消息列表
        """
        api_messages = []
        if system_prompt:
            api_messages.append({"role": "system", "content": system_prompt})
        for msg in messages:
            api_messages.append({"role": msg.role, "content": msg.content})
        return api_messages

    def chat(
        self,
        messages: List[ChatMessage],
        system_prompt: str = "",
        temperature: Optional[float] = None,
        max_tokens: Optional[int] = None,
    ) -> ChatResponse:
        """发送聊天请求到Ollama API。

        Args:
            messages: 消息列表
            system_prompt: 系统提示词
            temperature: 温度参数
            max_tokens: 最大token数

        Returns:
            聊天响应
        """
        api_messages = self._convert_messages(messages, system_prompt)

        payload: Dict[str, Any] = {
            "model": self.model,
            "messages": api_messages,
            "stream": False,
        }
        if temperature is not None:
            payload["options"] = payload.get("options", {})
            payload["options"]["temperature"] = temperature
        if max_tokens is not None:
            payload["options"] = payload.get("options", {})
            payload["options"]["num_predict"] = max_tokens

        self.log_debug(f"Ollama请求: model={self.model}, messages={len(api_messages)}")

        def do_request():
            return self._make_request(payload)

        result = self._retry_request(do_request)

        return ChatResponse(
            content=result.get("message", {}).get("content", ""),
            model=result.get("model", self.model),
            usage={
                "prompt_tokens": result.get("prompt_eval_count", 0),
                "completion_tokens": result.get("eval_count", 0),
                "total_tokens": result.get("prompt_eval_count", 0) + result.get("eval_count", 0),
            },
            finish_reason=result.get("done_reason", ""),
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

        api_messages = self._convert_messages(messages, system_prompt)

        payload: Dict[str, Any] = {
            "model": self.model,
            "messages": api_messages,
            "stream": True,
        }
        if temperature is not None:
            payload["options"] = payload.get("options", {})
            payload["options"]["temperature"] = temperature
        if max_tokens is not None:
            payload["options"] = payload.get("options", {})
            payload["options"]["num_predict"] = max_tokens

        url = f"{self.base_url}/api/chat"
        headers = {"Content-Type": "application/json"}

        try:
            with httpx.stream("POST", url, json=payload, headers=headers, timeout=self.timeout) as response:
                response.raise_for_status()
                for line in response.iter_lines():
                    if not line:
                        continue
                    try:
                        data = json.loads(line)
                        content = data.get("message", {}).get("content", "")
                        if content:
                            yield content
                        if data.get("done", False):
                            break
                    except json.JSONDecodeError:
                        continue
        except Exception as e:
            self.log_error(f"流式请求失败: {e}")
            raise

    def list_models(self) -> List[str]:
        """列出Ollama上可用的模型。

        Returns:
            模型名称列表
        """
        try:
            result = self._make_request_httpx({"action": "list"}) if True else {}
            # 使用单独的API端点
            import http.client
            from urllib.parse import urlparse

            parsed = urlparse(f"{self.base_url}/api/tags")
            if parsed.scheme == "https":
                conn = http.client.HTTPSConnection(
                    parsed.hostname, parsed.port or 443, timeout=self.timeout
                )
            else:
                conn = http.client.HTTPConnection(
                    parsed.hostname, parsed.port or 80, timeout=self.timeout
                )

            conn.request("GET", parsed.path or "/api/tags")
            response = conn.getresponse()
            response_data = response.read().decode("utf-8")
            conn.close()

            if response.status == 200:
                data = json.loads(response_data)
                return [m.get("name", "") for m in data.get("models", [])]
            return []
        except Exception as e:
            self.log_warning(f"获取模型列表失败: {e}")
            return []

    def check_connection(self) -> bool:
        """检查Ollama服务是否可用。

        Returns:
            服务是否可用
        """
        try:
            import http.client
            from urllib.parse import urlparse

            parsed = urlparse(self.base_url)
            if parsed.scheme == "https":
                conn = http.client.HTTPSConnection(
                    parsed.hostname, parsed.port or 443, timeout=5
                )
            else:
                conn = http.client.HTTPConnection(
                    parsed.hostname, parsed.port or 80, timeout=5
                )

            conn.request("GET", "/api/tags")
            response = conn.getresponse()
            conn.close()
            return response.status == 200
        except Exception:
            return False

    def validate_config(self) -> bool:
        """验证Ollama配置。

        Returns:
            配置是否有效
        """
        return bool(self.model and self.base_url)
