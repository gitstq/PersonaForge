"""
SQLite存储层

管理所有数据的持久化存储，包括分身信息、聊天记录、训练日志和评估结果。
"""

import os
import json
import sqlite3
from datetime import datetime
from typing import Any, Dict, List, Optional, Tuple

from ..utils.logger import LoggerMixin


class Database(LoggerMixin):
    """SQLite数据库管理类，提供所有数据表的CRUD操作。"""

    def __init__(self, db_path: str):
        """初始化数据库连接。

        Args:
            db_path: 数据库文件路径
        """
        self.db_path = db_path
        self._conn: Optional[sqlite3.Connection] = None
        self._init_db()

    def _get_conn(self) -> sqlite3.Connection:
        """获取数据库连接，如果未连接则建立连接。

        Returns:
            SQLite连接对象
        """
        if self._conn is None:
            # 确保数据库目录存在
            db_dir = os.path.dirname(self.db_path)
            if db_dir:
                os.makedirs(db_dir, exist_ok=True)
            self._conn = sqlite3.connect(self.db_path)
            self._conn.row_factory = sqlite3.Row
            self._conn.execute("PRAGMA journal_mode=WAL")
            self._conn.execute("PRAGMA foreign_keys=ON")
        return self._conn

    def _init_db(self) -> None:
        """初始化数据库表结构。"""
        conn = self._get_conn()
        cursor = conn.cursor()

        # 分身信息表
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS personas (
                id TEXT PRIMARY KEY,
                name TEXT NOT NULL,
                description TEXT DEFAULT '',
                system_prompt TEXT DEFAULT '',
                few_shots TEXT DEFAULT '[]',
                backend TEXT DEFAULT 'openai',
                model TEXT DEFAULT '',
                status TEXT DEFAULT 'created',
                style_analysis TEXT DEFAULT '{}',
                created_at TEXT NOT NULL,
                updated_at TEXT NOT NULL
            )
        """)

        # 聊天记录表
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS messages (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                persona_id TEXT,
                role TEXT NOT NULL,
                content TEXT NOT NULL,
                timestamp TEXT DEFAULT '',
                source TEXT DEFAULT '',
                metadata TEXT DEFAULT '{}',
                FOREIGN KEY (persona_id) REFERENCES personas(id) ON DELETE CASCADE
            )
        """)

        # 训练日志表
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS training_logs (
                id TEXT PRIMARY KEY,
                persona_id TEXT NOT NULL,
                status TEXT DEFAULT 'pending',
                backend TEXT DEFAULT '',
                model TEXT DEFAULT '',
                epochs INTEGER DEFAULT 1,
                messages_used INTEGER DEFAULT 0,
                duration_seconds REAL DEFAULT 0,
                error_message TEXT DEFAULT '',
                created_at TEXT NOT NULL,
                FOREIGN KEY (persona_id) REFERENCES personas(id) ON DELETE CASCADE
            )
        """)

        # 评估结果表
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS evaluations (
                id TEXT PRIMARY KEY,
                persona_id TEXT NOT NULL,
                similarity_score REAL DEFAULT 0,
                quality_score REAL DEFAULT 0,
                coherence_score REAL DEFAULT 0,
                style_score REAL DEFAULT 0,
                overall_score REAL DEFAULT 0,
                details TEXT DEFAULT '{}',
                created_at TEXT NOT NULL,
                FOREIGN KEY (persona_id) REFERENCES personas(id) ON DELETE CASCADE
            )
        """)

        # 部署记录表
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS deployments (
                id TEXT PRIMARY KEY,
                persona_id TEXT NOT NULL,
                platform TEXT NOT NULL,
                status TEXT DEFAULT 'pending',
                config TEXT DEFAULT '{}',
                endpoint TEXT DEFAULT '',
                created_at TEXT NOT NULL,
                updated_at TEXT NOT NULL,
                FOREIGN KEY (persona_id) REFERENCES personas(id) ON DELETE CASCADE
            )
        """)

        # 创建索引
        cursor.execute("CREATE INDEX IF NOT EXISTS idx_messages_persona ON messages(persona_id)")
        cursor.execute("CREATE INDEX IF NOT EXISTS idx_messages_role ON messages(role)")
        cursor.execute("CREATE INDEX IF NOT EXISTS idx_training_persona ON training_logs(persona_id)")
        cursor.execute("CREATE INDEX IF NOT EXISTS idx_eval_persona ON evaluations(persona_id)")
        cursor.execute("CREATE INDEX IF NOT EXISTS idx_deploy_persona ON deployments(persona_id)")

        conn.commit()
        self.log_info(f"数据库初始化完成: {self.db_path}")

    def close(self) -> None:
        """关闭数据库连接。"""
        if self._conn:
            self._conn.close()
            self._conn = None
            self.log_debug("数据库连接已关闭")

    # ==================== 分身管理 ====================

    def create_persona(
        self,
        persona_id: str,
        name: str,
        description: str = "",
        backend: str = "openai",
        model: str = "",
    ) -> Dict[str, Any]:
        """创建新的分身记录。

        Args:
            persona_id: 分身唯一ID
            name: 分身名称
            description: 分身描述
            backend: LLM后端
            model: 模型名称

        Returns:
            分身信息字典
        """
        conn = self._get_conn()
        now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        cursor = conn.cursor()
        cursor.execute(
            """INSERT INTO personas (id, name, description, system_prompt, few_shots,
               backend, model, status, style_analysis, created_at, updated_at)
               VALUES (?, ?, ?, '', '[]', ?, ?, 'created', '{}', ?, ?)""",
            (persona_id, name, description, backend, model, now, now),
        )
        conn.commit()
        self.log_info(f"创建分身: {name} ({persona_id})")
        return self.get_persona(persona_id)

    def get_persona(self, persona_id: str) -> Optional[Dict[str, Any]]:
        """获取分身信息。

        Args:
            persona_id: 分身ID

        Returns:
            分身信息字典，不存在则返回None
        """
        conn = self._get_conn()
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM personas WHERE id = ?", (persona_id,))
        row = cursor.fetchone()
        if row:
            result = dict(row)
            result["few_shots"] = json.loads(result.get("few_shots", "[]"))
            result["style_analysis"] = json.loads(result.get("style_analysis", "{}"))
            return result
        return None

    def list_personas(self) -> List[Dict[str, Any]]:
        """列出所有分身。

        Returns:
            分身信息列表
        """
        conn = self._get_conn()
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM personas ORDER BY created_at DESC")
        results = []
        for row in cursor.fetchall():
            result = dict(row)
            result["few_shots"] = json.loads(result.get("few_shots", "[]"))
            result["style_analysis"] = json.loads(result.get("style_analysis", "{}"))
            results.append(result)
        return results

    def update_persona(self, persona_id: str, **kwargs: Any) -> bool:
        """更新分身信息。

        Args:
            persona_id: 分身ID
            **kwargs: 要更新的字段

        Returns:
            是否更新成功
        """
        allowed_fields = {
            "name", "description", "system_prompt", "few_shots", "backend",
            "model", "status", "style_analysis"
        }
        updates = {k: v for k, v in kwargs.items() if k in allowed_fields}
        if not updates:
            return False

        # 序列化特殊字段
        if "few_shots" in updates and isinstance(updates["few_shots"], (list, dict)):
            updates["few_shots"] = json.dumps(updates["few_shots"], ensure_ascii=False)
        if "style_analysis" in updates and isinstance(updates["style_analysis"], dict):
            updates["style_analysis"] = json.dumps(updates["style_analysis"], ensure_ascii=False)

        updates["updated_at"] = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        set_clause = ", ".join(f"{k} = ?" for k in updates)
        values = list(updates.values()) + [persona_id]

        conn = self._get_conn()
        cursor = conn.cursor()
        cursor.execute(f"UPDATE personas SET {set_clause} WHERE id = ?", values)
        conn.commit()
        self.log_debug(f"更新分身 {persona_id}: {list(updates.keys())}")
        return cursor.rowcount > 0

    def delete_persona(self, persona_id: str) -> bool:
        """删除分身及其所有关联数据。

        Args:
            persona_id: 分身ID

        Returns:
            是否删除成功
        """
        conn = self._get_conn()
        cursor = conn.cursor()
        # 删除关联数据
        cursor.execute("DELETE FROM messages WHERE persona_id = ?", (persona_id,))
        cursor.execute("DELETE FROM training_logs WHERE persona_id = ?", (persona_id,))
        cursor.execute("DELETE FROM evaluations WHERE persona_id = ?", (persona_id,))
        cursor.execute("DELETE FROM deployments WHERE persona_id = ?", (persona_id,))
        cursor.execute("DELETE FROM personas WHERE id = ?", (persona_id,))
        conn.commit()
        self.log_info(f"删除分身: {persona_id}")
        return cursor.rowcount > 0

    # ==================== 消息管理 ====================

    def add_message(
        self,
        persona_id: Optional[str],
        role: str,
        content: str,
        timestamp: str = "",
        source: str = "",
        metadata: Optional[Dict] = None,
    ) -> int:
        """添加一条聊天记录。

        Args:
            persona_id: 关联的分身ID
            role: 角色（user/assistant）
            content: 消息内容
            timestamp: 时间戳
            source: 数据来源
            metadata: 元数据

        Returns:
            消息ID
        """
        conn = self._get_conn()
        cursor = conn.cursor()
        meta_json = json.dumps(metadata or {}, ensure_ascii=False)
        cursor.execute(
            """INSERT INTO messages (persona_id, role, content, timestamp, source, metadata)
               VALUES (?, ?, ?, ?, ?, ?)""",
            (persona_id, role, content, timestamp, source, meta_json),
        )
        conn.commit()
        return cursor.lastrowid  # type: ignore

    def add_messages_batch(
        self,
        messages: List[Dict[str, str]],
        persona_id: Optional[str] = None,
        source: str = "",
    ) -> int:
        """批量添加聊天记录。

        Args:
            messages: 消息列表，每条包含role和content
            persona_id: 关联的分身ID
            source: 数据来源

        Returns:
            添加的消息数量
        """
        conn = self._get_conn()
        cursor = conn.cursor()
        count = 0
        for msg in messages:
            role = msg.get("role", "user")
            content = msg.get("content", "")
            timestamp = msg.get("timestamp", "")
            meta_json = json.dumps({}, ensure_ascii=False)
            cursor.execute(
                """INSERT INTO messages (persona_id, role, content, timestamp, source, metadata)
                   VALUES (?, ?, ?, ?, ?, ?)""",
                (persona_id, role, content, timestamp, source, meta_json),
            )
            count += 1
        conn.commit()
        self.log_info(f"批量添加 {count} 条消息 (来源: {source})")
        return count

    def get_messages(
        self,
        persona_id: Optional[str] = None,
        role: Optional[str] = None,
        limit: int = 100,
        offset: int = 0,
    ) -> List[Dict[str, Any]]:
        """获取聊天记录。

        Args:
            persona_id: 分身ID
            role: 角色过滤
            limit: 返回数量限制
            offset: 偏移量

        Returns:
            消息列表
        """
        conn = self._get_conn()
        cursor = conn.cursor()

        conditions = []
        params: List[Any] = []

        if persona_id:
            conditions.append("persona_id = ?")
            params.append(persona_id)
        if role:
            conditions.append("role = ?")
            params.append(role)

        where_clause = " AND ".join(conditions) if conditions else "1=1"
        query = f"SELECT * FROM messages WHERE {where_clause} ORDER BY id ASC LIMIT ? OFFSET ?"
        params.extend([limit, offset])

        cursor.execute(query, params)
        results = []
        for row in cursor.fetchall():
            result = dict(row)
            result["metadata"] = json.loads(result.get("metadata", "{}"))
            results.append(result)
        return results

    def get_message_count(self, persona_id: Optional[str] = None) -> int:
        """获取消息数量。

        Args:
            persona_id: 分身ID

        Returns:
            消息数量
        """
        conn = self._get_conn()
        cursor = conn.cursor()
        if persona_id:
            cursor.execute("SELECT COUNT(*) FROM messages WHERE persona_id = ?", (persona_id,))
        else:
            cursor.execute("SELECT COUNT(*) FROM messages")
        return cursor.fetchone()[0]  # type: ignore

    def clear_messages(self, persona_id: Optional[str] = None) -> int:
        """清空聊天记录。

        Args:
            persona_id: 分身ID，为None则清空所有

        Returns:
            删除的消息数量
        """
        conn = self._get_conn()
        cursor = conn.cursor()
        if persona_id:
            cursor.execute("DELETE FROM messages WHERE persona_id = ?", (persona_id,))
        else:
            cursor.execute("DELETE FROM messages")
        conn.commit()
        deleted = cursor.rowcount
        self.log_info(f"清空 {deleted} 条消息")
        return deleted

    # ==================== 训练日志 ====================

    def create_training_log(
        self,
        log_id: str,
        persona_id: str,
        backend: str = "",
        model: str = "",
        epochs: int = 1,
    ) -> Dict[str, Any]:
        """创建训练日志。

        Args:
            log_id: 日志ID
            persona_id: 分身ID
            backend: LLM后端
            model: 模型名称
            epochs: 训练轮数

        Returns:
            训练日志字典
        """
        conn = self._get_conn()
        now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        cursor = conn.cursor()
        cursor.execute(
            """INSERT INTO training_logs (id, persona_id, status, backend, model, epochs, created_at)
               VALUES (?, ?, 'pending', ?, ?, ?, ?)""",
            (log_id, persona_id, backend, model, epochs, now),
        )
        conn.commit()
        return self.get_training_log(log_id)

    def get_training_log(self, log_id: str) -> Optional[Dict[str, Any]]:
        """获取训练日志。

        Args:
            log_id: 日志ID

        Returns:
            训练日志字典
        """
        conn = self._get_conn()
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM training_logs WHERE id = ?", (log_id,))
        row = cursor.fetchone()
        return dict(row) if row else None

    def update_training_log(self, log_id: str, **kwargs: Any) -> bool:
        """更新训练日志。

        Args:
            log_id: 日志ID
            **kwargs: 要更新的字段

        Returns:
            是否更新成功
        """
        allowed = {"status", "messages_used", "duration_seconds", "error_message"}
        updates = {k: v for k, v in kwargs.items() if k in allowed}
        if not updates:
            return False

        set_clause = ", ".join(f"{k} = ?" for k in updates)
        values = list(updates.values()) + [log_id]

        conn = self._get_conn()
        cursor = conn.cursor()
        cursor.execute(f"UPDATE training_logs SET {set_clause} WHERE id = ?", values)
        conn.commit()
        return cursor.rowcount > 0

    def get_training_logs(self, persona_id: Optional[str] = None) -> List[Dict[str, Any]]:
        """获取训练日志列表。

        Args:
            persona_id: 分身ID过滤

        Returns:
            训练日志列表
        """
        conn = self._get_conn()
        cursor = conn.cursor()
        if persona_id:
            cursor.execute(
                "SELECT * FROM training_logs WHERE persona_id = ? ORDER BY created_at DESC",
                (persona_id,),
            )
        else:
            cursor.execute("SELECT * FROM training_logs ORDER BY created_at DESC")
        return [dict(row) for row in cursor.fetchall()]

    # ==================== 评估结果 ====================

    def save_evaluation(
        self,
        eval_id: str,
        persona_id: str,
        similarity_score: float = 0,
        quality_score: float = 0,
        coherence_score: float = 0,
        style_score: float = 0,
        overall_score: float = 0,
        details: Optional[Dict] = None,
    ) -> Dict[str, Any]:
        """保存评估结果。

        Args:
            eval_id: 评估ID
            persona_id: 分身ID
            similarity_score: 相似度评分
            quality_score: 质量评分
            coherence_score: 连贯性评分
            style_score: 风格评分
            overall_score: 综合评分
            details: 详细评估数据

        Returns:
            评估结果字典
        """
        conn = self._get_conn()
        now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        details_json = json.dumps(details or {}, ensure_ascii=False)
        cursor = conn.cursor()
        cursor.execute(
            """INSERT INTO evaluations
               (id, persona_id, similarity_score, quality_score, coherence_score,
                style_score, overall_score, details, created_at)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)""",
            (eval_id, persona_id, similarity_score, quality_score, coherence_score,
             style_score, overall_score, details_json, now),
        )
        conn.commit()
        self.log_info(f"保存评估结果: {eval_id} (综合评分: {overall_score})")
        return self.get_evaluation(eval_id)

    def get_evaluation(self, eval_id: str) -> Optional[Dict[str, Any]]:
        """获取评估结果。

        Args:
            eval_id: 评估ID

        Returns:
            评估结果字典
        """
        conn = self._get_conn()
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM evaluations WHERE id = ?", (eval_id,))
        row = cursor.fetchone()
        if row:
            result = dict(row)
            result["details"] = json.loads(result.get("details", "{}"))
            return result
        return None

    def get_evaluations(self, persona_id: Optional[str] = None) -> List[Dict[str, Any]]:
        """获取评估结果列表。

        Args:
            persona_id: 分身ID过滤

        Returns:
            评估结果列表
        """
        conn = self._get_conn()
        cursor = conn.cursor()
        if persona_id:
            cursor.execute(
                "SELECT * FROM evaluations WHERE persona_id = ? ORDER BY created_at DESC",
                (persona_id,),
            )
        else:
            cursor.execute("SELECT * FROM evaluations ORDER BY created_at DESC")
        results = []
        for row in cursor.fetchall():
            result = dict(row)
            result["details"] = json.loads(result.get("details", "{}"))
            results.append(result)
        return results

    # ==================== 部署记录 ====================

    def save_deployment(
        self,
        deploy_id: str,
        persona_id: str,
        platform: str,
        config: Optional[Dict] = None,
        endpoint: str = "",
    ) -> Dict[str, Any]:
        """保存部署记录。

        Args:
            deploy_id: 部署ID
            persona_id: 分身ID
            platform: 部署平台
            config: 部署配置
            endpoint: 服务端点

        Returns:
            部署记录字典
        """
        conn = self._get_conn()
        now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        config_json = json.dumps(config or {}, ensure_ascii=False)
        cursor = conn.cursor()
        cursor.execute(
            """INSERT INTO deployments
               (id, persona_id, platform, status, config, endpoint, created_at, updated_at)
               VALUES (?, ?, ?, 'pending', ?, ?, ?, ?)""",
            (deploy_id, persona_id, platform, config_json, endpoint, now, now),
        )
        conn.commit()
        self.log_info(f"创建部署记录: {deploy_id} -> {platform}")
        return self.get_deployment(deploy_id)

    def get_deployment(self, deploy_id: str) -> Optional[Dict[str, Any]]:
        """获取部署记录。

        Args:
            deploy_id: 部署ID

        Returns:
            部署记录字典
        """
        conn = self._get_conn()
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM deployments WHERE id = ?", (deploy_id,))
        row = cursor.fetchone()
        if row:
            result = dict(row)
            result["config"] = json.loads(result.get("config", "{}"))
            return result
        return None

    def update_deployment(self, deploy_id: str, **kwargs: Any) -> bool:
        """更新部署记录。

        Args:
            deploy_id: 部署ID
            **kwargs: 要更新的字段

        Returns:
            是否更新成功
        """
        allowed = {"status", "config", "endpoint"}
        updates = {k: v for k, v in kwargs.items() if k in allowed}
        if not updates:
            return False

        if "config" in updates and isinstance(updates["config"], dict):
            updates["config"] = json.dumps(updates["config"], ensure_ascii=False)
        updates["updated_at"] = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

        set_clause = ", ".join(f"{k} = ?" for k in updates)
        values = list(updates.values()) + [deploy_id]

        conn = self._get_conn()
        cursor = conn.cursor()
        cursor.execute(f"UPDATE deployments SET {set_clause} WHERE id = ?", values)
        conn.commit()
        return cursor.rowcount > 0

    def get_deployments(self, persona_id: Optional[str] = None) -> List[Dict[str, Any]]:
        """获取部署记录列表。

        Args:
            persona_id: 分身ID过滤

        Returns:
            部署记录列表
        """
        conn = self._get_conn()
        cursor = conn.cursor()
        if persona_id:
            cursor.execute(
                "SELECT * FROM deployments WHERE persona_id = ? ORDER BY created_at DESC",
                (persona_id,),
            )
        else:
            cursor.execute("SELECT * FROM deployments ORDER BY created_at DESC")
        results = []
        for row in cursor.fetchall():
            result = dict(row)
            result["config"] = json.loads(result.get("config", "{}"))
            results.append(result)
        return results
