"""
部署引擎

支持将训练好的分身部署到不同平台，包括内置Web服务器和配置导出。
"""

import json
import os
import threading
from http.server import HTTPServer, BaseHTTPRequestHandler
from typing import Any, Dict, List, Optional
from urllib.parse import parse_qs

from ..llm.base import ChatMessage, LLMBackend
from ..llm.openai_backend import OpenAIBackend
from ..llm.anthropic_backend import AnthropicBackend
from ..llm.ollama_backend import OllamaBackend
from ..storage.database import Database
from ..utils.logger import LoggerMixin
from ..utils.helpers import generate_id, format_timestamp


class ChatHandler(BaseHTTPRequestHandler):
    """HTTP聊天请求处理器。"""

    # 类变量，由Deployer设置
    persona_data: Dict[str, Any] = {}
    llm_backend: Optional[LLMBackend] = None
    chat_history: Dict[str, List[ChatMessage]] = {}

    def log_message(self, format, *args):
        """重写日志方法。"""
        pass  # 使用我们自己的日志系统

    def _send_json_response(self, data: Dict[str, Any], status: int = 200) -> None:
        """发送JSON响应。

        Args:
            data: 响应数据
            status: HTTP状态码
        """
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Methods", "GET, POST, OPTIONS")
        self.send_header("Access-Control-Allow-Headers", "Content-Type")
        self.end_headers()
        self.wfile.write(json.dumps(data, ensure_ascii=False).encode("utf-8"))

    def do_OPTIONS(self) -> None:
        """处理CORS预检请求。"""
        self.send_response(200)
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Methods", "GET, POST, OPTIONS")
        self.send_header("Access-Control-Allow-Headers", "Content-Type")
        self.end_headers()

    def do_GET(self) -> None:
        """处理GET请求。"""
        if self.path == "/" or self.path == "/index.html":
            self._serve_chat_page()
        elif self.path == "/api/persona":
            self._send_json_response({
                "name": self.persona_data.get("name", ""),
                "description": self.persona_data.get("description", ""),
                "status": self.persona_data.get("status", ""),
                "backend": self.persona_data.get("backend", ""),
            })
        elif self.path.startswith("/api/history"):
            session_id = self._get_session_id()
            history = self.chat_history.get(session_id, [])
            self._send_json_response({
                "session_id": session_id,
                "messages": [m.to_dict() for m in history],
            })
        else:
            self._send_json_response({"error": "Not Found"}, 404)

    def do_POST(self) -> None:
        """处理POST请求。"""
        if self.path == "/api/chat":
            self._handle_chat()
        elif self.path == "/api/chat/stream":
            self._handle_chat_stream()
        elif self.path == "/api/reset":
            self._handle_reset()
        else:
            self._send_json_response({"error": "Not Found"}, 404)

    def _handle_chat(self) -> None:
        """处理聊天请求。"""
        try:
            content_length = int(self.headers.get("Content-Length", 0))
            body = self.rfile.read(content_length).decode("utf-8")
            data = json.loads(body) if body else {}

            user_message = data.get("message", "").strip()
            if not user_message:
                self._send_json_response({"error": "消息不能为空"}, 400)
                return

            session_id = self._get_session_id()

            # 获取聊天历史
            if session_id not in self.chat_history:
                self.chat_history[session_id] = []

            # 添加用户消息
            self.chat_history[session_id].append(
                ChatMessage(role="user", content=user_message)
            )

            # 构建消息列表（包含few-shot示例）
            messages = self._build_messages(session_id)

            # 调用LLM
            if self.llm_backend is None:
                self._send_json_response({"error": "LLM后端未配置"}, 500)
                return

            system_prompt = self.persona_data.get("system_prompt", "")
            response = self.llm_backend.chat(messages, system_prompt=system_prompt)

            # 添加助手回复到历史
            self.chat_history[session_id].append(
                ChatMessage(role="assistant", content=response.content)
            )

            self._send_json_response({
                "response": response.content,
                "model": response.model,
                "usage": response.usage,
                "session_id": session_id,
            })

        except json.JSONDecodeError:
            self._send_json_response({"error": "无效的JSON"}, 400)
        except Exception as e:
            self._send_json_response({"error": str(e)}, 500)

    def _handle_chat_stream(self) -> None:
        """处理流式聊天请求。"""
        try:
            content_length = int(self.headers.get("Content-Length", 0))
            body = self.rfile.read(content_length).decode("utf-8")
            data = json.loads(body) if body else {}

            user_message = data.get("message", "").strip()
            if not user_message:
                self._send_json_response({"error": "消息不能为空"}, 400)
                return

            session_id = self._get_session_id()

            if session_id not in self.chat_history:
                self.chat_history[session_id] = []

            self.chat_history[session_id].append(
                ChatMessage(role="user", content=user_message)
            )

            messages = self._build_messages(session_id)

            if self.llm_backend is None:
                self._send_json_response({"error": "LLM后端未配置"}, 500)
                return

            # 流式响应
            self.send_response(200)
            self.send_header("Content-Type", "text/event-stream; charset=utf-8")
            self.send_header("Cache-Control", "no-cache")
            self.send_header("Access-Control-Allow-Origin", "*")
            self.end_headers()

            system_prompt = self.persona_data.get("system_prompt", "")
            full_response = ""
            for chunk in self.llm_backend.chat_stream(messages, system_prompt=system_prompt):
                full_response += chunk
                self.wfile.write(f"data: {json.dumps({'chunk': chunk}, ensure_ascii=False)}\n\n".encode("utf-8"))
                self.wfile.flush()

            self.wfile.write(b"data: [DONE]\n\n")
            self.wfile.flush()

            self.chat_history[session_id].append(
                ChatMessage(role="assistant", content=full_response)
            )

        except Exception as e:
            try:
                self._send_json_response({"error": str(e)}, 500)
            except Exception:
                pass

    def _handle_reset(self) -> None:
        """重置聊天历史。"""
        session_id = self._get_session_id()
        self.chat_history[session_id] = []
        self._send_json_response({"status": "ok", "session_id": session_id})

    def _get_session_id(self) -> str:
        """获取或创建会话ID。"""
        params = parse_qs(self.path.split("?")[1] if "?" in self.path else "")
        return params.get("session_id", ["default"])[0]

    def _build_messages(self, session_id: str) -> List[ChatMessage]:
        """构建发送给LLM的消息列表。

        Args:
            session_id: 会话ID

        Returns:
            消息列表
        """
        messages: List[ChatMessage] = []

        # 添加few-shot示例
        few_shots = self.persona_data.get("few_shots", [])
        for shot in few_shots[:3]:  # 限制few-shot数量避免token过多
            for msg in shot:
                messages.append(ChatMessage(role=msg["role"], content=msg["content"]))

        # 添加历史消息（最近10轮）
        history = self.chat_history.get(session_id, [])
        recent = history[-20:]  # 最近20条消息
        messages.extend(recent)

        return messages

    def _serve_chat_page(self) -> None:
        """提供聊天页面。"""
        html = """<!DOCTYPE html>
<html lang="zh-CN">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>PersonaForge Chat</title>
    <style>
        * { margin: 0; padding: 0; box-sizing: border-box; }
        body { font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif;
               background: #f5f5f5; height: 100vh; display: flex; flex-direction: column; }
        .header { background: #2c3e50; color: white; padding: 16px 20px;
                  box-shadow: 0 2px 4px rgba(0,0,0,0.1); }
        .header h1 { font-size: 18px; font-weight: 500; }
        .header .subtitle { font-size: 12px; opacity: 0.7; margin-top: 4px; }
        .chat-container { flex: 1; overflow-y: auto; padding: 20px; max-width: 800px;
                         width: 100%; margin: 0 auto; }
        .message { margin-bottom: 16px; display: flex; }
        .message.user { justify-content: flex-end; }
        .message .bubble { max-width: 70%; padding: 10px 14px; border-radius: 12px;
                          font-size: 14px; line-height: 1.5; word-wrap: break-word; }
        .message.assistant .bubble { background: white; border: 1px solid #e0e0e0;
                                    border-bottom-left-radius: 4px; }
        .message.user .bubble { background: #2c3e50; color: white;
                               border-bottom-right-radius: 4px; }
        .input-area { padding: 16px 20px; background: white; border-top: 1px solid #e0e0e0;
                     display: flex; gap: 8px; max-width: 800px; width: 100%; margin: 0 auto; }
        .input-area input { flex: 1; padding: 10px 14px; border: 1px solid #ddd;
                           border-radius: 20px; font-size: 14px; outline: none; }
        .input-area input:focus { border-color: #2c3e50; }
        .input-area button { padding: 10px 20px; background: #2c3e50; color: white;
                            border: none; border-radius: 20px; cursor: pointer;
                            font-size: 14px; }
        .input-area button:hover { background: #34495e; }
        .input-area button:disabled { background: #95a5a6; cursor: not-allowed; }
        .typing { color: #999; font-size: 12px; padding: 4px 0; }
    </style>
</head>
<body>
    <div class="header">
        <h1 id="persona-name">PersonaForge Chat</h1>
        <div class="subtitle" id="persona-desc">AI聊天分身</div>
    </div>
    <div class="chat-container" id="chat-container"></div>
    <div class="input-area">
        <input type="text" id="message-input" placeholder="输入消息..." autocomplete="off">
        <button id="send-btn" onclick="sendMessage()">发送</button>
    </div>
    <script>
        const container = document.getElementById('chat-container');
        const input = document.getElementById('message-input');
        const sendBtn = document.getElementById('send-btn');

        // 加载分身信息
        fetch('/api/persona').then(r => r.json()).then(data => {
            if (data.name) document.getElementById('persona-name').textContent = data.name;
            if (data.description) document.getElementById('persona-desc').textContent = data.description;
        });

        input.addEventListener('keydown', e => { if (e.key === 'Enter') sendMessage(); });

        function addMessage(role, content) {
            const div = document.createElement('div');
            div.className = 'message ' + role;
            div.innerHTML = '<div class="bubble">' + escapeHtml(content) + '</div>';
            container.appendChild(div);
            container.scrollTop = container.scrollHeight;
        }

        function escapeHtml(text) {
            const div = document.createElement('div');
            div.textContent = text;
            return div.innerHTML;
        }

        async function sendMessage() {
            const message = input.value.trim();
            if (!message) return;
            input.value = '';
            sendBtn.disabled = true;
            addMessage('user', message);

            try {
                const res = await fetch('/api/chat', {
                    method: 'POST',
                    headers: { 'Content-Type': 'application/json' },
                    body: JSON.stringify({ message })
                });
                const data = await res.json();
                if (data.error) { addMessage('assistant', 'Error: ' + data.error); }
                else { addMessage('assistant', data.response); }
            } catch (e) {
                addMessage('assistant', 'Connection error');
            }
            sendBtn.disabled = false;
            input.focus();
        }
    </script>
</body>
</html>"""
        self.send_response(200)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.end_headers()
        self.wfile.write(html.encode("utf-8"))


class Deployer(LoggerMixin):
    """分身部署引擎。"""

    def __init__(self, db: Database, config: Dict[str, Any]):
        """初始化部署引擎。

        Args:
            db: 数据库实例
            config: 配置字典
        """
        self.db = db
        self.config = config
        self._server: Optional[HTTPServer] = None
        self._server_thread: Optional[threading.Thread] = None

    def deploy(
        self,
        persona_id: str,
        platform: str = "web",
        deploy_config: Optional[Dict[str, Any]] = None,
    ) -> Dict[str, Any]:
        """部署分身到指定平台。

        Args:
            persona_id: 分身ID
            platform: 部署平台（web/telegram/qq/wechat）
            deploy_config: 部署配置

        Returns:
            部署结果字典
        """
        # 获取分身信息
        persona = self.db.get_persona(persona_id)
        if not persona:
            raise ValueError(f"分身不存在: {persona_id}")

        if persona.get("status") != "trained":
            raise ValueError(f"分身尚未训练完成，当前状态: {persona.get('status')}")

        deploy_id = generate_id("deploy")

        if platform == "web":
            return self._deploy_web(persona, deploy_id, deploy_config)
        elif platform in ("telegram", "qq", "wechat"):
            return self._export_config(persona, deploy_id, platform, deploy_config)
        else:
            raise ValueError(f"不支持的平台: {platform}")

    def _deploy_web(
        self,
        persona: Dict[str, Any],
        deploy_id: str,
        deploy_config: Optional[Dict[str, Any]] = None,
    ) -> Dict[str, Any]:
        """部署到Web平台（内置HTTP服务器）。

        Args:
            persona: 分身信息
            deploy_id: 部署ID
            deploy_config: 部署配置

        Returns:
            部署结果
        """
        config = deploy_config or {}
        host = config.get("host", self.config.get("deploy.web_host", "0.0.0.0"))
        port = config.get("port", self.config.get("deploy.web_port", 8080))

        # 初始化LLM后端
        backend_name = persona.get("backend", "openai")
        backend_config = self.config.get(f"llm.{backend_name}", {})
        model = persona.get("model", backend_config.get("model", ""))

        llm = self._create_llm_backend(backend_name, backend_config, model)

        # 设置ChatHandler类变量
        ChatHandler.persona_data = {
            "name": persona["name"],
            "description": persona.get("description", ""),
            "status": persona.get("status", ""),
            "backend": backend_name,
            "system_prompt": persona.get("system_prompt", ""),
            "few_shots": persona.get("few_shots", []),
        }
        ChatHandler.llm_backend = llm

        # 创建并启动服务器
        try:
            self._server = HTTPServer((host, port), ChatHandler)
        except OSError as e:
            raise RuntimeError(f"无法启动Web服务器 ({host}:{port}): {e}")

        def serve():
            self.log_info(f"Web服务器启动: http://{host}:{port}")
            self._server.serve_forever()

        self._server_thread = threading.Thread(target=serve, daemon=True)
        self._server_thread.start()

        endpoint = f"http://localhost:{port}"
        self.log_info(f"分身 '{persona['name']}' 已部署到 {endpoint}")

        # 保存部署记录
        self.db.save_deployment(
            deploy_id=deploy_id,
            persona_id=persona["id"],
            platform="web",
            config={"host": host, "port": port},
            endpoint=endpoint,
        )
        self.db.update_deployment(deploy_id, status="running")

        return {
            "deploy_id": deploy_id,
            "platform": "web",
            "endpoint": endpoint,
            "status": "running",
            "message": f"分身已部署到 {endpoint}，按Ctrl+C停止",
        }

    def _export_config(
        self,
        persona: Dict[str, Any],
        deploy_id: str,
        platform: str,
        deploy_config: Optional[Dict[str, Any]] = None,
    ) -> Dict[str, Any]:
        """导出平台对接配置文件。

        Args:
            persona: 分身信息
            deploy_id: 部署ID
            platform: 目标平台
            deploy_config: 额外配置

        Returns:
            部署结果
        """
        config = deploy_config or {}
        backend_name = persona.get("backend", "openai")
        backend_config = self.config.get(f"llm.{backend_name}", {})

        export_data = {
            "persona_name": persona["name"],
            "persona_id": persona["id"],
            "platform": platform,
            "system_prompt": persona.get("system_prompt", ""),
            "few_shots": persona.get("few_shots", [])[:5],
            "backend": backend_name,
            "model": persona.get("model", backend_config.get("model", "")),
            "temperature": backend_config.get("temperature", 0.7),
            "max_tokens": backend_config.get("max_tokens", 2048),
            "custom_config": config,
        }

        # 保存导出配置
        self.db.save_deployment(
            deploy_id=deploy_id,
            persona_id=persona["id"],
            platform=platform,
            config=export_data,
        )
        self.db.update_deployment(deploy_id, status="config_exported")

        return {
            "deploy_id": deploy_id,
            "platform": platform,
            "status": "config_exported",
            "config": export_data,
            "message": f"已生成 {platform} 平台对接配置",
        }

    def _create_llm_backend(
        self, backend_name: str, backend_config: Dict[str, Any], model: str
    ) -> LLMBackend:
        """创建LLM后端实例。

        Args:
            backend_name: 后端名称
            backend_config: 后端配置
            model: 模型名称

        Returns:
            LLM后端实例
        """
        if backend_name == "openai":
            return OpenAIBackend(
                api_key=backend_config.get("api_key", ""),
                base_url=backend_config.get("base_url", "https://api.openai.com/v1"),
                model=model or backend_config.get("model", "gpt-3.5-turbo"),
                temperature=backend_config.get("temperature", 0.7),
                max_tokens=backend_config.get("max_tokens", 2048),
            )
        elif backend_name == "anthropic":
            return AnthropicBackend(
                api_key=backend_config.get("api_key", ""),
                model=model or backend_config.get("model", "claude-3-sonnet-20240229"),
                temperature=backend_config.get("temperature", 0.7),
                max_tokens=backend_config.get("max_tokens", 2048),
            )
        elif backend_name == "ollama":
            return OllamaBackend(
                base_url=backend_config.get("base_url", "http://localhost:11434"),
                model=model or backend_config.get("model", "llama3"),
                temperature=backend_config.get("temperature", 0.7),
                max_tokens=backend_config.get("max_tokens", 2048),
            )
        else:
            raise ValueError(f"不支持的后端: {backend_name}")

    def stop(self) -> None:
        """停止Web服务器。"""
        if self._server:
            self._server.shutdown()
            self._server = None
            self.log_info("Web服务器已停止")

    def get_deployments(self, persona_id: Optional[str] = None) -> List[Dict[str, Any]]:
        """获取部署记录列表。

        Args:
            persona_id: 分身ID过滤

        Returns:
            部署记录列表
        """
        return self.db.get_deployments(persona_id)
