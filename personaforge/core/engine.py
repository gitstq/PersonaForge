"""
主引擎协调器

协调各个模块，提供统一的高层接口。
"""

import os
from typing import Any, Dict, List, Optional

from ..storage.database import Database
from ..utils.config import Config
from ..utils.logger import LoggerMixin, get_logger
from ..utils.helpers import generate_id, format_timestamp, ensure_dir
from ..adapters.base import ChatRecord
from ..adapters.wechat import WeChatAdapter
from ..adapters.telegram import TelegramAdapter
from ..adapters.qq import QQAdapter
from ..adapters.whatsapp import WhatsAppAdapter
from ..adapters.json_import import JSONImportAdapter
from ..privacy.filter import PrivacyFilter
from ..privacy.rules import BUILTIN_RULES
from .trainer import Trainer
from .deployer import Deployer
from .evaluator import Evaluator


class Engine(LoggerMixin):
    """PersonaForge主引擎，协调所有子模块。"""

    def __init__(self, config_path: Optional[str] = None):
        """初始化引擎。

        Args:
            config_path: 配置文件路径
        """
        self.config = Config(config_path)
        self._db: Optional[Database] = None
        self._trainer: Optional[Trainer] = None
        self._deployer: Optional[Deployer] = None
        self._evaluator: Optional[Evaluator] = None

    @property
    def db(self) -> Database:
        """获取数据库实例（延迟初始化）。

        Returns:
            数据库实例
        """
        if self._db is None:
            db_path = self.config.get_db_path()
            # 确保数据库目录存在
            ensure_dir(os.path.dirname(db_path))
            self._db = Database(db_path)
        return self._db

    @property
    def trainer(self) -> Trainer:
        """获取训练引擎实例。

        Returns:
            训练引擎
        """
        if self._trainer is None:
            self._trainer = Trainer(self.db, self.config.data)
        return self._trainer

    @property
    def deployer(self) -> Deployer:
        """获取部署引擎实例。

        Returns:
            部署引擎
        """
        if self._deployer is None:
            self._deployer = Deployer(self.db, self.config.data)
        return self._deployer

    @property
    def evaluator(self) -> Evaluator:
        """获取评估引擎实例。

        Returns:
            评估引擎
        """
        if self._evaluator is None:
            self._evaluator = Evaluator(self.db, self.config.data)
        return self._evaluator

    def init_project(self, config_path: Optional[str] = None) -> str:
        """初始化项目，创建默认配置文件。

        Args:
            config_path: 配置文件保存路径

        Returns:
            配置文件路径
        """
        if config_path is None:
            config_path = os.path.expanduser("~/.personaforge/config.yaml")

        ensure_dir(os.path.dirname(config_path))

        # 如果配置文件已存在，不覆盖
        if os.path.exists(config_path):
            self.log_info(f"配置文件已存在: {config_path}")
            return config_path

        self.config.save(config_path)
        self.log_info(f"已创建配置文件: {config_path}")
        return config_path

    def import_chat(
        self,
        file_path: str,
        source: str = "json",
        persona_name: str = "",
        persona_desc: str = "",
        user_name: str = "user",
        assistant_name: str = "assistant",
    ) -> Dict[str, Any]:
        """导入聊天记录。

        Args:
            file_path: 文件路径
            source: 数据来源（wechat/telegram/qq/whatsapp/json）
            persona_name: 分身名称
            persona_desc: 分身描述
            user_name: 用户名称
            assistant_name: 助手名称

        Returns:
            导入结果
        """
        # 获取适配器
        adapter = self._get_adapter(source, user_name, assistant_name)

        # 解析文件
        records = adapter.parse(file_path)

        if not records:
            raise ValueError(f"未能从文件中解析出聊天记录: {file_path}")

        # 创建分身
        persona_id = generate_id("persona")
        name = persona_name or os.path.splitext(os.path.basename(file_path))[0]

        self.db.create_persona(
            persona_id=persona_id,
            name=name,
            description=persona_desc,
        )

        # 保存消息
        messages = [r.to_dict() for r in records]
        count = self.db.add_messages_batch(messages, persona_id=persona_id, source=source)

        self.log_info(f"导入完成: {count}条消息 -> 分身 '{name}' ({persona_id})")

        return {
            "persona_id": persona_id,
            "persona_name": name,
            "message_count": count,
            "source": source,
        }

    def filter_messages(
        self,
        persona_id: str,
        strict: bool = False,
        custom_keywords: Optional[List[str]] = None,
    ) -> Dict[str, Any]:
        """对分身的聊天记录执行隐私过滤。

        Args:
            persona_id: 分身ID
            strict: 是否使用严格模式
            custom_keywords: 自定义关键词

        Returns:
            过滤结果
        """
        # 获取消息
        messages = self.db.get_messages(persona_id=persona_id, limit=10000)
        if not messages:
            raise ValueError(f"分身没有聊天记录: {persona_id}")

        # 创建过滤器
        privacy_config = self.config.get("privacy", {})
        filter_engine = PrivacyFilter(
            rules=BUILTIN_RULES,
            strict_mode=strict or privacy_config.get("strict_mode", False),
            custom_keywords=custom_keywords or privacy_config.get("custom_words", []),
        )

        # 执行过滤
        filtered_messages, report = filter_engine.filter_messages(
            [m.to_dict() for m in messages] if hasattr(messages[0], 'to_dict') else messages
        )

        # 更新数据库中的消息
        self.db.clear_messages(persona_id)
        self.db.add_messages_batch(filtered_messages, persona_id=persona_id, source="filtered")

        return {
            "persona_id": persona_id,
            "total_messages": report.total_messages,
            "filtered_messages": report.filtered_messages,
            "total_detections": report.total_detections,
            "report": report.summary(),
        }

    def train_persona(
        self,
        persona_id: str,
        backend: str = "",
        model: str = "",
        epochs: int = 1,
    ) -> Dict[str, Any]:
        """训练分身。

        Args:
            persona_id: 分身ID
            backend: LLM后端
            model: 模型名称
            epochs: 训练轮数

        Returns:
            训练结果
        """
        backend = backend or self.config.get("llm.default_backend", "openai")
        return self.trainer.train(
            persona_id=persona_id,
            backend=backend,
            model=model,
            epochs=epochs,
            max_messages=self.config.get("training.max_messages", 500),
            few_shot_count=self.config.get("training.few_shot_count", 10),
        )

    def evaluate_persona(
        self,
        persona_id: str,
        backend: str = "",
        model: str = "",
    ) -> Dict[str, Any]:
        """评估分身。

        Args:
            persona_id: 分身ID
            backend: LLM后端
            model: 模型名称

        Returns:
            评估结果
        """
        return self.evaluator.evaluate(persona_id, backend=backend, model=model)

    def deploy_persona(
        self,
        persona_id: str,
        platform: str = "web",
        deploy_config: Optional[Dict[str, Any]] = None,
    ) -> Dict[str, Any]:
        """部署分身。

        Args:
            persona_id: 分身ID
            platform: 部署平台
            deploy_config: 部署配置

        Returns:
            部署结果
        """
        return self.deployer.deploy(persona_id, platform, deploy_config)

    def chat(
        self,
        persona_id: str,
        message: str,
        backend: str = "",
        model: str = "",
    ) -> str:
        """与分身对话（单轮）。

        Args:
            persona_id: 分身ID
            message: 用户消息
            backend: LLM后端
            model: 模型名称

        Returns:
            分身回复
        """
        persona = self.db.get_persona(persona_id)
        if not persona:
            raise ValueError(f"分身不存在: {persona_id}")

        if persona.get("status") != "trained":
            raise ValueError(f"分身尚未训练完成")

        backend = backend or persona.get("backend", "openai")
        backend_config = self.config.get(f"llm.{backend}", {})
        eval_model = model or persona.get("model", "") or backend_config.get("model", "")

        llm = self.trainer.get_llm_backend(backend, backend_config)
        if model:
            llm.model = model

        # 构建消息
        from ..llm.base import ChatMessage
        messages: List[ChatMessage] = []

        # 添加few-shot
        for shot in persona.get("few_shots", [])[:3]:
            for msg in shot:
                messages.append(ChatMessage(role=msg["role"], content=msg["content"]))

        # 添加用户消息
        messages.append(ChatMessage(role="user", content=message))

        response = llm.chat(messages, system_prompt=persona.get("system_prompt", ""))
        return response.content

    def chat_interactive(self, persona_id: str) -> None:
        """交互式对话模式。

        Args:
            persona_id: 分身ID
        """
        persona = self.db.get_persona(persona_id)
        if not persona:
            print(f"错误: 分身不存在 ({persona_id})")
            return

        if persona.get("status") != "trained":
            print(f"错误: 分身尚未训练完成，当前状态: {persona.get('status')}")
            return

        print(f"\n=== 与 {persona['name']} 对话 ===")
        print("输入 'quit' 或 'exit' 退出\n")

        # 对话历史
        history: List[Dict[str, str]] = []

        backend = persona.get("backend", "openai")
        backend_config = self.config.get(f"llm.{backend}", {})
        llm = self.trainer.get_llm_backend(backend, backend_config)

        while True:
            try:
                user_input = input("你: ").strip()
            except (EOFError, KeyboardInterrupt):
                print("\n再见！")
                break

            if not user_input:
                continue
            if user_input.lower() in ("quit", "exit", "退出"):
                print("再见！")
                break

            # 构建消息
            from ..llm.base import ChatMessage
            messages: List[ChatMessage] = []

            # 添加few-shot
            for shot in persona.get("few_shots", [])[:2]:
                for msg in shot:
                    messages.append(ChatMessage(role=msg["role"], content=msg["content"]))

            # 添加历史
            for h in history[-10:]:
                messages.append(ChatMessage(role=h["role"], content=h["content"]))

            # 添加当前消息
            messages.append(ChatMessage(role="user", content=user_input))

            try:
                response = llm.chat(messages, system_prompt=persona.get("system_prompt", ""))
                print(f"{persona['name']}: {response.content}\n")

                # 更新历史
                history.append({"role": "user", "content": user_input})
                history.append({"role": "assistant", "content": response.content})

            except Exception as e:
                print(f"错误: {e}\n")

    def list_personas(self) -> List[Dict[str, Any]]:
        """列出所有分身。

        Returns:
            分身列表
        """
        return self.db.list_personas()

    def export_persona(
        self,
        persona_id: str,
        export_format: str = "json",
    ) -> str:
        """导出分身数据。

        Args:
            persona_id: 分身ID
            export_format: 导出格式（json/markdown）

        Returns:
            导出的内容字符串
        """
        persona = self.db.get_persona(persona_id)
        if not persona:
            raise ValueError(f"分身不存在: {persona_id}")

        messages = self.db.get_messages(persona_id=persona_id, limit=10000)

        if export_format == "json":
            export_data = {
                "persona": {
                    "id": persona["id"],
                    "name": persona["name"],
                    "description": persona.get("description", ""),
                    "status": persona.get("status", ""),
                    "backend": persona.get("backend", ""),
                    "model": persona.get("model", ""),
                    "system_prompt": persona.get("system_prompt", ""),
                    "few_shots": persona.get("few_shots", []),
                    "style_analysis": persona.get("style_analysis", {}),
                    "created_at": persona.get("created_at", ""),
                    "updated_at": persona.get("updated_at", ""),
                },
                "messages": [
                    {
                        "role": m.get("role", ""),
                        "content": m.get("content", ""),
                        "timestamp": m.get("timestamp", ""),
                    }
                    for m in messages
                ],
                "evaluations": self.db.get_evaluations(persona_id),
            }
            import json
            return json.dumps(export_data, ensure_ascii=False, indent=2)

        elif export_format == "markdown":
            lines = [
                f"# {persona['name']}",
                "",
                f"**描述**: {persona.get('description', '无')}",
                f"**状态**: {persona.get('status', '')}",
                f"**后端**: {persona.get('backend', '')} / {persona.get('model', '')}",
                f"**创建时间**: {persona.get('created_at', '')}",
                "",
                "## 人格描述",
                "",
                persona.get("system_prompt", "无"),
                "",
                "## 风格分析",
                "",
            ]

            style = persona.get("style_analysis", {})
            if style:
                for key, value in style.items():
                    lines.append(f"- **{key}**: {value}")
            else:
                lines.append("无风格分析数据")

            lines.extend(["", "## 对话示例", ""])
            for shot in persona.get("few_shots", [])[:5]:
                for msg in shot:
                    role_label = "用户" if msg["role"] == "user" else persona["name"]
                    lines.append(f"**{role_label}**: {msg['content']}")
                lines.append("")

            return "\n".join(lines)

        else:
            raise ValueError(f"不支持的导出格式: {export_format}")

    def _get_adapter(
        self, source: str, user_name: str, assistant_name: str
    ):
        """获取对应的数据适配器。

        Args:
            source: 数据来源
            user_name: 用户名称
            assistant_name: 助手名称

        Returns:
            适配器实例
        """
        adapters = {
            "wechat": lambda: WeChatAdapter(user_name, assistant_name),
            "telegram": lambda: TelegramAdapter(user_name, assistant_name),
            "qq": lambda: QQAdapter(user_name, assistant_name),
            "whatsapp": lambda: WhatsAppAdapter(user_name, assistant_name),
            "json": lambda: JSONImportAdapter(user_name, assistant_name),
        }

        if source not in adapters:
            raise ValueError(
                f"不支持的数据来源: {source}。"
                f"支持: {', '.join(adapters.keys())}"
            )

        return adapters[source]()

    def close(self) -> None:
        """关闭引擎，释放资源。"""
        if self._deployer:
            self._deployer.stop()
        if self._db:
            self._db.close()
        self.log_info("引擎已关闭")
