"""
训练引擎核心

通过分析聊天记录生成人格system prompt和few-shot示例，实现基于prompt engineering的人格复现。
"""

import json
import random
import re
import time
from collections import Counter
from typing import Any, Dict, List, Optional, Tuple

from ..llm.base import ChatMessage, LLMBackend
from ..llm.openai_backend import OpenAIBackend
from ..llm.anthropic_backend import AnthropicBackend
from ..llm.ollama_backend import OllamaBackend
from ..storage.database import Database
from ..utils.logger import LoggerMixin
from ..utils.helpers import (
    generate_id,
    format_timestamp,
    count_tokens_approx,
    print_progress,
    chunk_list,
)


class StyleAnalyzer(LoggerMixin):
    """对话风格分析器，从聊天记录中提取风格特征。"""

    def analyze(self, messages: List[Dict[str, str]]) -> Dict[str, Any]:
        """分析聊天记录中的对话风格特征。

        Args:
            messages: 消息列表，每条包含role和content

        Returns:
            风格分析结果字典
        """
        self.log_info(f"开始分析 {len(messages)} 条消息的风格特征")

        # 分离用户和助手消息
        user_msgs = [m for m in messages if m.get("role") == "user"]
        assistant_msgs = [m for m in messages if m.get("role") == "assistant"]

        if not assistant_msgs:
            self.log_warning("没有找到助手消息，无法分析风格")
            return {}

        analysis: Dict[str, Any] = {
            "total_messages": len(messages),
            "user_message_count": len(user_msgs),
            "assistant_message_count": len(assistant_msgs),
        }

        # 1. 基本统计
        analysis["avg_message_length"] = self._calc_avg_length(assistant_msgs)
        analysis["message_length_distribution"] = self._length_distribution(assistant_msgs)

        # 2. 常用语气词和表达
        analysis["common_particles"] = self._extract_particles(assistant_msgs)
        analysis["common_expressions"] = self._extract_common_expressions(assistant_msgs)
        analysis["common_emojis"] = self._extract_emojis(assistant_msgs)

        # 3. 回复模式
        analysis["reply_patterns"] = self._analyze_reply_patterns(assistant_msgs)
        analysis["sentence_patterns"] = self._analyze_sentence_patterns(assistant_msgs)

        # 4. 话题偏好
        analysis["topic_keywords"] = self._extract_topic_keywords(messages)

        # 5. 语言特征
        analysis["language_features"] = self._analyze_language_features(assistant_msgs)

        # 6. 对话节奏
        analysis["conversation_rhythm"] = self._analyze_rhythm(assistant_msgs)

        self.log_info("风格分析完成")
        return analysis

    def _calc_avg_length(self, messages: List[Dict[str, str]]) -> float:
        """计算平均消息长度。

        Args:
            messages: 消息列表

        Returns:
            平均字符数
        """
        if not messages:
            return 0.0
        total = sum(len(m.get("content", "")) for m in messages)
        return total / len(messages)

    def _length_distribution(self, messages: List[Dict[str, str]]) -> Dict[str, int]:
        """统计消息长度分布。

        Args:
            messages: 消息列表

        Returns:
            长度分布字典
        """
        distribution = {"short": 0, "medium": 0, "long": 0, "very_long": 0}
        for msg in messages:
            length = len(msg.get("content", ""))
            if length <= 20:
                distribution["short"] += 1
            elif length <= 100:
                distribution["medium"] += 1
            elif length <= 300:
                distribution["long"] += 1
            else:
                distribution["very_long"] += 1
        return distribution

    def _extract_particles(self, messages: List[Dict[str, str]], top_n: int = 20) -> List[str]:
        """提取常用语气词。

        Args:
            messages: 消息列表
            top_n: 返回前N个

        Returns:
            语气词列表
        """
        # 中文和英文常用语气词
        cn_particles = [
            "啊", "呢", "吧", "嘛", "哦", "哈", "呀", "啦", "哎",
            "嗯", "噢", "嘿", "哇", "哟", "唉", "噗", "额", "诶",
            "哼", "切", "喔", "嘤", "嗷", "哒", "喵",
        ]
        en_particles = [
            "haha", "lol", "omg", "wow", "hmm", "uh", "um",
            "oh", "ah", "hey", "well", "like", "actually",
            "literally", "basically", "honestly", "right",
        ]

        counter = Counter()
        for msg in messages:
            content = msg.get("content", "")
            for p in cn_particles + en_particles:
                if p in content.lower():
                    counter[p] += 1

        return [item[0] for item in counter.most_common(top_n)]

    def _extract_common_expressions(
        self, messages: List[Dict[str, str]], top_n: int = 15
    ) -> List[str]:
        """提取常用表达。

        Args:
            messages: 消息列表
            top_n: 返回前N个

        Returns:
            常用表达列表
        """
        counter = Counter()
        for msg in messages:
            content = msg.get("content", "")
            # 提取3-10个字符的短语
            words = []
            for length in range(3, 11):
                for i in range(len(content) - length + 1):
                    phrase = content[i : i + length].strip()
                    if phrase and not phrase.isspace():
                        words.append(phrase)
            counter.update(words)

        # 过滤掉过于常见的无意义短语
        noise = {"的", "了", "是", "在", "我", "你", "他", "她", "它", "这", "那", "有", "不"}
        filtered = [(phrase, count) for phrase, count in counter.most_common(100)
                    if phrase not in noise and count >= 2]
        return [item[0] for item in filtered[:top_n]]

    def _extract_emojis(self, messages: List[Dict[str, str]], top_n: int = 10) -> List[str]:
        """提取常用表情符号。

        Args:
            messages: 消息列表
            top_n: 返回前N个

        Returns:
            表情符号列表
        """
        import re
        emoji_pattern = re.compile(
            "["
            "\U0001F600-\U0001F64F"
            "\U0001F300-\U0001F5FF"
            "\U0001F680-\U0001F6FF"
            "\U0001F1E0-\U0001F1FF"
            "\U00002702-\U000027B0"
            "\U000024C2-\U0001F251"
            "\U0001f926-\U0001f937"
            "\U00010000-\U0010ffff"
            "\u2640-\u2642"
            "\u2600-\u2B55"
            "\u200d"
            "\u23cf"
            "\u23e9"
            "\u231a"
            "\ufe0f"
            "\u3030"
            "]+",
            flags=re.UNICODE,
        )

        counter = Counter()
        for msg in messages:
            emojis = emoji_pattern.findall(msg.get("content", ""))
            counter.update(emojis)

        return [item[0] for item in counter.most_common(top_n)]

    def _analyze_reply_patterns(
        self, messages: List[Dict[str, str]]
    ) -> Dict[str, Any]:
        """分析回复模式。

        Args:
            messages: 消息列表

        Returns:
            回复模式字典
        """
        patterns: Dict[str, Any] = {
            "question_ratio": 0.0,
            "exclamation_ratio": 0.0,
            "ellipsis_ratio": 0.0,
            "avg_sentences_per_message": 0.0,
            "starts_with_greeting": 0.0,
            "ends_with_emoji": 0.0,
        }

        if not messages:
            return patterns

        question_count = 0
        exclamation_count = 0
        ellipsis_count = 0
        total_sentences = 0
        greeting_starts = 0
        emoji_ends = 0

        greetings = ["你好", "嗨", "hi", "hello", "hey", "早上好", "晚上好", "下午好", "早"]

        for msg in messages:
            content = msg.get("content", "")
            if not content:
                continue

            if "?" in content or "？" in content:
                question_count += 1
            if "!" in content or "！" in content:
                exclamation_count += 1
            if "..." in content or "…" in content or "。。。" in content:
                ellipsis_count += 1

            # 句子数量（按句号、问号、感叹号分割）
            sentences = [s for s in re.split(r'[。！？!?]', content) if s.strip()]
            total_sentences += len(sentences) if sentences else 1

            # 问候语开头
            content_lower = content.lower().strip()
            if any(content_lower.startswith(g) for g in greetings):
                greeting_starts += 1

            # 表情结尾
            if content and (content[-1] in "😂🤣😊😍🥰😘😎🤗🤔😅😄😁🥳🎉👍❤️" or
                           content[-1] in "~～"):
                emoji_ends += 1

        total = len(messages)
        patterns["question_ratio"] = round(question_count / total, 3)
        patterns["exclamation_ratio"] = round(exclamation_count / total, 3)
        patterns["ellipsis_ratio"] = round(ellipsis_count / total, 3)
        patterns["avg_sentences_per_message"] = round(total_sentences / total, 1)
        patterns["starts_with_greeting"] = round(greeting_starts / total, 3)
        patterns["ends_with_emoji"] = round(emoji_ends / total, 3)

        return patterns

    def _analyze_sentence_patterns(
        self, messages: List[Dict[str, str]]
    ) -> Dict[str, int]:
        """分析句子模式。

        Args:
            messages: 消息列表

        Returns:
            句子模式统计
        """
        patterns = Counter()

        for msg in messages:
            content = msg.get("content", "")
            if not content:
                continue

            # 检测各种模式
            if re.match(r'^(好的|好|OK|ok|嗯|行|可以|没问题)', content):
                patterns["affirmative_start"] += 1
            if re.search(r'[!！]{2,}$', content):
                patterns["excited_ending"] += 1
            if re.search(r'[?？]{2,}', content):
                patterns["multiple_questions"] += 1
            if re.search(r'[。.]{3,}', content):
                patterns["trailing_dots"] += 1
            if len(content) <= 5:
                patterns["very_short"] += 1
            if re.match(r'^[（(]', content):
                patterns["parenthesis_start"] += 1
            if "哈哈" in content or "233" in content or "hhh" in content.lower():
                patterns["laughter"] += 1

        return dict(patterns.most_common(10))

    def _extract_topic_keywords(
        self, messages: List[Dict[str, str]], top_n: int = 20
    ) -> List[str]:
        """提取话题关键词。

        Args:
            messages: 消息列表
            top_n: 返回前N个

        Returns:
            关键词列表
        """
        import re
        counter = Counter()

        for msg in messages:
            content = msg.get("content", "")
            # 提取中文词组（2-4个字）
            cn_words = re.findall(r'[\u4e00-\u9fff]{2,4}', content)
            counter.update(cn_words)

        # 过滤停用词
        stop_words = {
            "这个", "那个", "什么", "怎么", "为什么", "可以", "没有",
            "不是", "一个", "自己", "他们", "我们", "你们", "知道",
            "觉得", "时候", "已经", "现在", "然后", "但是", "因为",
            "所以", "如果", "虽然", "就是", "还是", "或者", "而且",
        }
        filtered = [(w, c) for w, c in counter.most_common(200)
                    if w not in stop_words and c >= 2]
        return [item[0] for item in filtered[:top_n]]

    def _analyze_language_features(
        self, messages: List[Dict[str, str]]
    ) -> Dict[str, Any]:
        """分析语言特征。

        Args:
            messages: 消息列表

        Returns:
            语言特征字典
        """
        features: Dict[str, Any] = {
            "chinese_ratio": 0.0,
            "english_ratio": 0.0,
            "emoji_ratio": 0.0,
            "punctuation_style": "normal",
            "formality_level": "casual",
        }

        if not messages:
            return features

        total_chars = 0
        cn_chars = 0
        en_chars = 0
        emoji_chars = 0

        import re
        for msg in messages:
            content = msg.get("content", "")
            total_chars += len(content)
            cn_chars += len(re.findall(r'[\u4e00-\u9fff]', content))
            en_chars += len(re.findall(r'[a-zA-Z]', content))
            emoji_chars += len(re.findall(r'[\U0001F600-\U0001F64F\U0001F300-\U0001F5FF]', content))

        if total_chars > 0:
            features["chinese_ratio"] = round(cn_chars / total_chars, 3)
            features["english_ratio"] = round(en_chars / total_chars, 3)
            features["emoji_ratio"] = round(emoji_chars / total_chars, 3)

        # 判断标点风格
        cn_punct = sum(1 for m in messages if any(p in m.get("content", "") for p in "，。！？；："))
        en_punct = sum(1 for m in messages if any(p in m.get("content", "") for p in ",.!?;:"))
        if cn_punct > en_punct * 2:
            features["punctuation_style"] = "chinese"
        elif en_punct > cn_punct * 2:
            features["punctuation_style"] = "english"
        else:
            features["punctuation_style"] = "mixed"

        # 判断正式程度
        avg_len = self._calc_avg_length(messages)
        if avg_len > 100:
            features["formality_level"] = "formal"
        elif avg_len > 30:
            features["formality_level"] = "semi-formal"
        else:
            features["formality_level"] = "casual"

        return features

    def _analyze_rhythm(self, messages: List[Dict[str, str]]) -> Dict[str, float]:
        """分析对话节奏。

        Args:
            messages: 消息列表

        Returns:
            节奏特征字典
        """
        rhythm: Dict[str, float] = {
            "response_speed": 0.0,  # 回复速度（基于消息长度）
            "variety_score": 0.0,   # 多样性评分
        }

        if len(messages) < 2:
            return rhythm

        # 消息长度变化
        lengths = [len(m.get("content", "")) for m in messages]
        if lengths:
            avg = sum(lengths) / len(lengths)
            if avg > 0:
                variance = sum((l - avg) ** 2 for l in lengths) / len(lengths)
                rhythm["variety_score"] = round(min(variance / (avg ** 2), 1.0), 3)

        # 回复速度（用消息长度比例模拟）
        short_ratio = sum(1 for l in lengths if l <= 20) / len(lengths)
        rhythm["response_speed"] = round(1.0 - short_ratio, 3)

        return rhythm


class Trainer(LoggerMixin):
    """分身训练引擎。

    通过分析聊天记录生成人格描述（system prompt）和few-shot示例，
    实现基于prompt engineering的人格复现。
    """

    def __init__(self, db: Database, config: Dict[str, Any]):
        """初始化训练引擎。

        Args:
            db: 数据库实例
            config: 配置字典
        """
        self.db = db
        self.config = config
        self.analyzer = StyleAnalyzer()

    def get_llm_backend(
        self, backend_name: str, backend_config: Dict[str, Any]
    ) -> LLMBackend:
        """获取LLM后端实例。

        Args:
            backend_name: 后端名称
            backend_config: 后端配置

        Returns:
            LLM后端实例
        """
        if backend_name == "openai":
            return OpenAIBackend(
                api_key=backend_config.get("api_key", ""),
                base_url=backend_config.get("base_url", "https://api.openai.com/v1"),
                model=backend_config.get("model", "gpt-3.5-turbo"),
                temperature=backend_config.get("temperature", 0.7),
                max_tokens=backend_config.get("max_tokens", 2048),
            )
        elif backend_name == "anthropic":
            return AnthropicBackend(
                api_key=backend_config.get("api_key", ""),
                model=backend_config.get("model", "claude-3-sonnet-20240229"),
                temperature=backend_config.get("temperature", 0.7),
                max_tokens=backend_config.get("max_tokens", 2048),
            )
        elif backend_name == "ollama":
            return OllamaBackend(
                base_url=backend_config.get("base_url", "http://localhost:11434"),
                model=backend_config.get("model", "llama3"),
                temperature=backend_config.get("temperature", 0.7),
                max_tokens=backend_config.get("max_tokens", 2048),
            )
        else:
            raise ValueError(f"不支持的后端: {backend_name}")

    def train(
        self,
        persona_id: str,
        backend: str = "openai",
        model: str = "",
        epochs: int = 1,
        max_messages: int = 500,
        few_shot_count: int = 10,
    ) -> Dict[str, Any]:
        """训练分身。

        通过分析聊天记录生成人格system prompt和few-shot示例。

        Args:
            persona_id: 分身ID
            backend: LLM后端
            model: 模型名称
            epochs: 训练轮数
            max_messages: 最大使用消息数
            few_shot_count: few-shot示例数量

        Returns:
            训练结果字典
        """
        start_time = time.time()
        log_id = generate_id("train")

        # 创建训练日志
        self.db.create_training_log(
            log_id=log_id,
            persona_id=persona_id,
            backend=backend,
            model=model,
            epochs=epochs,
        )

        try:
            self.log_info(f"开始训练分身: {persona_id}")

            # 获取分身信息
            persona = self.db.get_persona(persona_id)
            if not persona:
                raise ValueError(f"分身不存在: {persona_id}")

            # 获取聊天记录
            messages = self.db.get_messages(persona_id=persona_id, limit=max_messages)
            if len(messages) < 10:
                raise ValueError(
                    f"聊天记录不足，至少需要10条，当前只有 {len(messages)} 条"
                )

            self.log_info(f"使用 {len(messages)} 条消息进行训练")

            # 步骤1: 分析对话风格
            print("步骤 1/3: 分析对话风格...")
            style_analysis = self.analyzer.analyze(messages)

            # 步骤2: 生成人格system prompt
            print("步骤 2/3: 生成人格描述...")
            system_prompt = self._generate_system_prompt(
                persona["name"],
                persona.get("description", ""),
                style_analysis,
                messages,
                backend,
                model,
            )

            # 步骤3: 选择few-shot示例
            print("步骤 3/3: 选择对话示例...")
            few_shots = self._select_few_shots(messages, few_shot_count)

            # 计算训练耗时
            duration = time.time() - start_time

            # 保存训练结果
            self.db.update_persona(
                persona_id,
                system_prompt=system_prompt,
                few_shots=few_shots,
                style_analysis=style_analysis,
                status="trained",
                backend=backend,
                model=model or self.config.get(f"llm.{backend}.model", ""),
            )

            # 更新训练日志
            self.db.update_training_log(
                log_id,
                status="completed",
                messages_used=len(messages),
                duration_seconds=round(duration, 2),
            )

            print(f"\n训练完成! 耗时: {duration:.1f}秒")
            print(f"人格描述长度: {len(system_prompt)} 字符")
            print(f"Few-shot示例数: {len(few_shots)} 对")

            return {
                "status": "success",
                "persona_id": persona_id,
                "system_prompt": system_prompt,
                "few_shots": few_shots,
                "style_analysis": style_analysis,
                "messages_used": len(messages),
                "duration": round(duration, 2),
                "backend": backend,
                "model": model,
            }

        except Exception as e:
            self.log_error(f"训练失败: {e}")
            self.db.update_training_log(log_id, status="failed", error_message=str(e))
            self.db.update_persona(persona_id, status="failed")
            raise

    def _generate_system_prompt(
        self,
        name: str,
        description: str,
        style_analysis: Dict[str, Any],
        messages: List[Dict[str, Any]],
        backend: str,
        model: str,
    ) -> str:
        """生成人格system prompt。

        如果有LLM后端可用，使用LLM辅助生成；否则使用模板生成。

        Args:
            name: 分身名称
            description: 分身描述
            style_analysis: 风格分析结果
            messages: 消息列表
            backend: LLM后端名称
            model: 模型名称

        Returns:
            人格system prompt
        """
        # 尝试使用LLM生成更精细的prompt
        try:
            backend_config = self.config.get(f"llm.{backend}", {})
            if backend_config.get("api_key") or backend == "ollama":
                llm = self.get_llm_backend(backend, backend_config)
                if model:
                    llm.model = model
                return self._llm_generate_prompt(llm, name, description, style_analysis)
        except Exception as e:
            self.log_warning(f"LLM生成prompt失败，使用模板生成: {e}")

        # 回退到模板生成
        return self._template_generate_prompt(name, description, style_analysis)

    def _llm_generate_prompt(
        self,
        llm: LLMBackend,
        name: str,
        description: str,
        style_analysis: Dict[str, Any],
    ) -> str:
        """使用LLM生成人格描述prompt。

        Args:
            llm: LLM后端
            name: 名称
            description: 描述
            style_analysis: 风格分析

        Returns:
            人格描述prompt
        """
        analysis_text = json.dumps(style_analysis, ensure_ascii=False, indent=2)

        prompt_messages = [
            ChatMessage(
                role="user",
                content=f"""请根据以下聊天风格分析数据，为AI聊天分身生成一段详细的人格描述（system prompt）。
分身名称：{name}
分身描述：{description or '无'}

风格分析数据：
{analysis_text}

请生成一段system prompt，要求：
1. 描述这个人的说话风格、语气特点
2. 列出常用的表达方式和口头禅
3. 描述回复的长度偏好和格式习惯
4. 描述话题偏好和态度倾向
5. 确保生成的prompt能让AI自然地模仿这种风格

直接输出system prompt内容，不要加任何前缀或解释。""",
            )
        ]

        response = llm.chat(prompt_messages, temperature=0.7)
        return response.content.strip()

    def _template_generate_prompt(
        self,
        name: str,
        description: str,
        style_analysis: Dict[str, Any],
    ) -> str:
        """使用模板生成人格描述prompt。

        Args:
            name: 名称
            description: 描述
            style_analysis: 风格分析

        Returns:
            人格描述prompt
        """
        particles = style_analysis.get("common_particles", [])[:10]
        expressions = style_analysis.get("common_expressions", [])[:10]
        emojis = style_analysis.get("common_emojis", [])[:5]
        reply_patterns = style_analysis.get("reply_patterns", {})
        language_features = style_analysis.get("language_features", {})
        length_dist = style_analysis.get("message_length_distribution", {})
        topic_keywords = style_analysis.get("topic_keywords", [])[:15]

        # 构建prompt
        parts = [
            f"你是{name}，一个真实的聊天对话者。",
        ]

        if description:
            parts.append(f"关于你：{description}")

        # 说话风格
        style_desc = "你的说话风格特点："
        if language_features.get("formality_level") == "casual":
            style_desc += "你说话比较随意、口语化。"
        elif language_features.get("formality_level") == "formal":
            style_desc += "你说话比较正式、有条理。"
        else:
            style_desc += "你说话风格介于正式和随意之间。"

        if language_features.get("punctuation_style") == "chinese":
            style_desc += "你习惯使用中文标点符号。"
        elif language_features.get("punctuation_style") == "english":
            style_desc += "你习惯使用英文标点符号。"

        avg_len = style_analysis.get("avg_message_length", 50)
        if avg_len <= 20:
            style_desc += "你通常回复很短，经常只有几个字。"
        elif avg_len <= 50:
            style_desc += "你回复通常简短精炼。"
        elif avg_len <= 150:
            style_desc += "你回复长度适中，会表达自己的想法。"
        else:
            style_desc += "你回复通常比较长，喜欢详细表达。"

        parts.append(style_desc)

        # 语气词
        if particles:
            parts.append(f"你常用的语气词：{'、'.join(particles)}")

        # 常用表达
        if expressions:
            parts.append(f"你常用的表达：{'、'.join(expressions)}")

        # 表情符号
        if emojis:
            parts.append(f"你常用的表情：{' '.join(emojis)}")

        # 回复模式
        if reply_patterns.get("question_ratio", 0) > 0.3:
            parts.append("你经常用反问来回应对方。")
        if reply_patterns.get("exclamation_ratio", 0) > 0.3:
            parts.append("你表达情绪时喜欢用感叹号。")
        if reply_patterns.get("starts_with_greeting", 0) > 0.2:
            parts.append("你经常以问候语开始对话。")

        # 话题
        if topic_keywords:
            parts.append(f"你常聊的话题涉及：{'、'.join(topic_keywords)}")

        # 重要指示
        parts.append(
            "重要：请始终保持以上风格特点，自然地模仿这种说话方式。"
            "不要刻意提及这些规则，而是让它们自然体现在你的回复中。"
        )

        return "\n".join(parts)

    def _select_few_shots(
        self, messages: List[Dict[str, Any]], count: int
    ) -> List[List[Dict[str, str]]]:
        """选择few-shot对话示例。

        选择有代表性的对话片段作为few-shot示例。

        Args:
            messages: 消息列表
            count: 示例数量

        Returns:
            few-shot示例列表，每个示例是一组对话
        """
        # 构建对话对（user-assistant配对）
        pairs: List[List[Dict[str, str]]] = []
        current_pair: List[Dict[str, str]] = []

        for msg in messages:
            role = msg.get("role", "")
            content = msg.get("content", "")

            if not content:
                continue

            if role == "user":
                if current_pair:
                    pairs.append(current_pair)
                    current_pair = []
                current_pair.append({"role": "user", "content": content})
            elif role == "assistant":
                if current_pair:
                    current_pair.append({"role": "assistant", "content": content})

        if current_pair:
            pairs.append(current_pair)

        # 过滤掉不完整的对话对
        complete_pairs = [p for p in pairs if len(p) >= 2]

        if not complete_pairs:
            return []

        # 按消息长度多样性选择
        selected = self._diverse_select(complete_pairs, count)

        # 转换格式
        few_shots = []
        for pair in selected:
            few_shots.append([
                {"role": m["role"], "content": m["content"]} for m in pair
            ])

        return few_shots

    def _diverse_select(
        self, pairs: List[List[Dict[str, str]]], count: int
    ) -> List[List[Dict[str, str]]]:
        """多样性选择，确保选出的对话对覆盖不同的长度和风格。

        Args:
            pairs: 对话对列表
            count: 选择数量

        Returns:
            选中的对话对列表
        """
        if len(pairs) <= count:
            return pairs

        # 按assistant回复长度排序
        def pair_length(pair):
            for m in reversed(pair):
                if m["role"] == "assistant":
                    return len(m["content"])
            return 0

        sorted_pairs = sorted(pairs, key=pair_length)

        # 均匀采样
        step = len(sorted_pairs) / count
        selected = []
        for i in range(count):
            idx = min(int(i * step), len(sorted_pairs) - 1)
            selected.append(sorted_pairs[idx])

        return selected

    def retrain(
        self,
        persona_id: str,
        backend: str = "openai",
        model: str = "",
        epochs: int = 1,
    ) -> Dict[str, Any]:
        """重新训练分身。

        Args:
            persona_id: 分身ID
            backend: LLM后端
            model: 模型名称
            epochs: 训练轮数

        Returns:
            训练结果
        """
        return self.train(persona_id, backend, model, epochs)
