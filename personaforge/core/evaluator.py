"""
对话质量评估与人格相似度评分引擎

提供多维度评估功能，包括人格相似度、回复质量、连贯性和风格一致性。
"""

import json
import random
from typing import Any, Dict, List, Optional

from ..llm.base import ChatMessage, LLMBackend
from ..llm.openai_backend import OpenAIBackend
from ..llm.anthropic_backend import AnthropicBackend
from ..llm.ollama_backend import OllamaBackend
from ..storage.database import Database
from ..utils.logger import LoggerMixin
from ..utils.helpers import generate_id, format_timestamp, count_tokens_approx


class Evaluator(LoggerMixin):
    """分身评估引擎。

    提供多维度评估：
    - 人格相似度评分
    - 回复质量评分
    - 连贯性评分
    - 风格一致性评分
    """

    def __init__(self, db: Database, config: Dict[str, Any]):
        """初始化评估引擎。

        Args:
            db: 数据库实例
            config: 配置字典
        """
        self.db = db
        self.config = config

    def _get_llm_backend(
        self, backend_name: str, backend_config: Dict[str, Any], model: str = ""
    ) -> LLMBackend:
        """获取LLM后端实例。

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

    def evaluate(
        self,
        persona_id: str,
        test_count: int = 5,
        backend: str = "",
        model: str = "",
    ) -> Dict[str, Any]:
        """全面评估分身质量。

        Args:
            persona_id: 分身ID
            test_count: 测试对话数量
            backend: 评估使用的LLM后端（为空则使用分身后端）
            model: 评估使用的模型

        Returns:
            评估结果字典
        """
        # 获取分身信息
        persona = self.db.get_persona(persona_id)
        if not persona:
            raise ValueError(f"分身不存在: {persona_id}")

        self.log_info(f"开始评估分身: {persona['name']}")

        # 获取聊天记录
        messages = self.db.get_messages(persona_id=persona_id, limit=100)
        if len(messages) < 5:
            raise ValueError("聊天记录不足，至少需要5条消息进行评估")

        # 初始化LLM后端
        eval_backend = backend or persona.get("backend", "openai")
        backend_config = self.config.get(f"llm.{eval_backend}", {})
        eval_model = model or persona.get("model", "") or backend_config.get("model", "")
        llm = self._get_llm_backend(eval_backend, backend_config, eval_model)

        # 执行各项评估
        print("评估中，请稍候...\n")

        # 1. 风格一致性评估
        print("  [1/4] 评估风格一致性...")
        style_score = self._evaluate_style_consistency(persona, messages, llm)

        # 2. 回复质量评估
        print("  [2/4] 评估回复质量...")
        quality_score = self._evaluate_response_quality(persona, messages, llm, test_count)

        # 3. 连贯性评估
        print("  [3/4] 评估对话连贯性...")
        coherence_score = self._evaluate_coherence(persona, llm)

        # 4. 人格相似度评估
        print("  [4/4] 评估人格相似度...")
        similarity_score = self._evaluate_personality_similarity(persona, messages, llm)

        # 计算综合评分
        overall_score = (
            style_score * 0.3 +
            quality_score * 0.25 +
            coherence_score * 0.2 +
            similarity_score * 0.25
        )

        details = {
            "style_score": style_score,
            "quality_score": quality_score,
            "coherence_score": coherence_score,
            "similarity_score": similarity_score,
            "test_count": test_count,
            "eval_backend": eval_backend,
            "eval_model": eval_model,
        }

        # 保存评估结果
        eval_id = generate_id("eval")
        self.db.save_evaluation(
            eval_id=eval_id,
            persona_id=persona_id,
            similarity_score=round(similarity_score, 2),
            quality_score=round(quality_score, 2),
            coherence_score=round(coherence_score, 2),
            style_score=round(style_score, 2),
            overall_score=round(overall_score, 2),
            details=details,
        )

        # 打印评估报告
        self._print_report(persona["name"], details, overall_score)

        return {
            "eval_id": eval_id,
            "persona_id": persona_id,
            "overall_score": round(overall_score, 2),
            "style_score": round(style_score, 2),
            "quality_score": round(quality_score, 2),
            "coherence_score": round(coherence_score, 2),
            "similarity_score": round(similarity_score, 2),
            "details": details,
        }

    def _evaluate_style_consistency(
        self,
        persona: Dict[str, Any],
        messages: List[Dict[str, Any]],
        llm: LLMBackend,
    ) -> float:
        """评估风格一致性。

        通过让分身回复测试消息，然后对比回复风格与原始聊天记录的风格。

        Args:
            persona: 分身信息
            messages: 原始消息
            llm: LLM后端

        Returns:
            风格一致性评分（0-100）
        """
        system_prompt = persona.get("system_prompt", "")
        few_shots = persona.get("few_shots", [])

        # 构建消息
        chat_messages: List[ChatMessage] = []
        for shot in few_shots[:2]:
            for msg in shot:
                chat_messages.append(ChatMessage(role=msg["role"], content=msg["content"]))

        # 测试问题
        test_questions = [
            "你最近怎么样？",
            "今天天气不错啊",
            "你觉得这件事怎么样？",
            "哈哈太有趣了",
            "你平时喜欢做什么？",
        ]

        # 获取原始助手消息样本
        assistant_msgs = [m for m in messages if m.get("role") == "assistant"]
        if not assistant_msgs:
            return 50.0

        # 计算原始消息的特征
        original_features = self._extract_text_features(
            [m.get("content", "") for m in assistant_msgs[:20]]
        )

        # 生成分身回复
        generated_features = {
            "avg_length": 0,
            "question_ratio": 0,
            "exclamation_ratio": 0,
            "emoji_ratio": 0,
        }

        responses = []
        for question in test_questions[:3]:
            try:
                test_msgs = chat_messages + [ChatMessage(role="user", content=question)]
                response = llm.chat(test_msgs, system_prompt=system_prompt)
                responses.append(response.content)
            except Exception as e:
                self.log_warning(f"风格评估请求失败: {e}")

        if responses:
            generated_features = self._extract_text_features(responses)

        # 计算相似度
        score = self._compare_features(original_features, generated_features)
        return min(max(score, 0), 100)

    def _evaluate_response_quality(
        self,
        persona: Dict[str, Any],
        messages: List[Dict[str, Any]],
        llm: LLMBackend,
        test_count: int,
    ) -> float:
        """评估回复质量。

        Args:
            persona: 分身信息
            messages: 原始消息
            llm: LLM后端
            test_count: 测试数量

        Returns:
            质量评分（0-100）
        """
        system_prompt = persona.get("system_prompt", "")
        few_shots = persona.get("few_shots", [])

        # 选择测试对话
        user_msgs = [m for m in messages if m.get("role") == "user" and m.get("content", "")]
        if len(user_msgs) < 3:
            return 50.0

        test_inputs = random.sample(user_msgs, min(test_count, len(user_msgs)))

        # 构建消息
        chat_messages: List[ChatMessage] = []
        for shot in few_shots[:2]:
            for msg in shot:
                chat_messages.append(ChatMessage(role=msg["role"], content=msg["content"]))

        quality_scores = []

        for test_msg in test_inputs:
            try:
                test_msgs = chat_messages + [
                    ChatMessage(role="user", content=test_msg["content"])
                ]
                response = llm.chat(test_msgs, system_prompt=system_prompt)

                # 评估回复质量
                score = self._score_response_quality(response.content)
                quality_scores.append(score)
            except Exception as e:
                self.log_warning(f"质量评估请求失败: {e}")

        if not quality_scores:
            return 50.0

        return sum(quality_scores) / len(quality_scores)

    def _evaluate_coherence(
        self,
        persona: Dict[str, Any],
        llm: LLMBackend,
    ) -> float:
        """评估对话连贯性。

        Args:
            persona: 分身信息
            llm: LLM后端

        Returns:
            连贯性评分（0-100）
        """
        system_prompt = persona.get("system_prompt", "")
        few_shots = persona.get("few_shots", [])

        # 多轮对话测试
        conversation = [
            "你好！",
            "最近在忙什么？",
            "听起来挺有意思的",
            "你觉得呢？",
        ]

        chat_messages: List[ChatMessage] = []
        for shot in few_shots[:2]:
            for msg in shot:
                chat_messages.append(ChatMessage(role=msg["role"], content=msg["content"]))

        responses = []
        for user_msg in conversation:
            try:
                chat_messages.append(ChatMessage(role="user", content=user_msg))
                response = llm.chat(chat_messages, system_prompt=system_prompt)
                responses.append(response.content)
                chat_messages.append(ChatMessage(role="assistant", content=response.content))
            except Exception as e:
                self.log_warning(f"连贯性评估请求失败: {e}")
                break

        if len(responses) < 2:
            return 50.0

        # 评估连贯性
        coherence_score = self._score_coherence(conversation, responses)
        return min(max(coherence_score, 0), 100)

    def _evaluate_personality_similarity(
        self,
        persona: Dict[str, Any],
        messages: List[Dict[str, Any]],
        llm: LLMBackend,
    ) -> float:
        """评估人格相似度。

        使用LLM作为裁判来评估分身回复与原始人格的相似度。

        Args:
            persona: 分身信息
            messages: 原始消息
            llm: LLM后端

        Returns:
            相似度评分（0-100）
        """
        system_prompt = persona.get("system_prompt", "")
        few_shots = persona.get("few_shots", [])

        # 获取原始对话样本
        assistant_msgs = [m for m in messages if m.get("role") == "assistant"]
        if not assistant_msgs:
            return 50.0

        # 选择2-3条原始助手回复
        samples = random.sample(assistant_msgs, min(3, len(assistant_msgs)))

        # 找到对应的用户消息
        original_pairs = []
        for sample in samples:
            idx = messages.index(sample)
            if idx > 0:
                prev = messages[idx - 1]
                if prev.get("role") == "user":
                    original_pairs.append({
                        "user": prev["content"],
                        "assistant": sample["content"],
                    })

        if not original_pairs:
            return 50.0

        # 用分身重新回复相同的问题
        chat_messages: List[ChatMessage] = []
        for shot in few_shots[:2]:
            for msg in shot:
                chat_messages.append(ChatMessage(role=msg["role"], content=msg["content"]))

        similarity_scores = []
        for pair in original_pairs[:2]:
            try:
                test_msgs = chat_messages + [
                    ChatMessage(role="user", content=pair["user"])
                ]
                response = llm.chat(test_msgs, system_prompt=system_prompt)

                # 对比原始回复和分身回复
                score = self._compare_responses(pair["assistant"], response.content)
                similarity_scores.append(score)
            except Exception as e:
                self.log_warning(f"相似度评估请求失败: {e}")

        if not similarity_scores:
            return 50.0

        return sum(similarity_scores) / len(similarity_scores)

    def _extract_text_features(self, texts: List[str]) -> Dict[str, float]:
        """提取文本特征。

        Args:
            texts: 文本列表

        Returns:
            特征字典
        """
        if not texts:
            return {
                "avg_length": 0,
                "question_ratio": 0,
                "exclamation_ratio": 0,
                "emoji_ratio": 0,
            }

        total_len = sum(len(t) for t in texts)
        question_count = sum(1 for t in texts if "?" in t or "？" in t)
        exclamation_count = sum(1 for t in texts if "!" in t or "！" in t)

        import re
        emoji_pattern = re.compile(
            "[\U0001F600-\U0001F64F\U0001F300-\U0001F5FF\U0001F680-\U0001F6FF]"
        )
        emoji_count = sum(len(emoji_pattern.findall(t)) for t in texts)
        total_chars = sum(len(t) for t in texts)

        return {
            "avg_length": total_len / len(texts),
            "question_ratio": question_count / len(texts),
            "exclamation_ratio": exclamation_count / len(texts),
            "emoji_ratio": emoji_count / total_chars if total_chars > 0 else 0,
        }

    def _compare_features(
        self, original: Dict[str, float], generated: Dict[str, float]
    ) -> float:
        """比较两组文本特征的相似度。

        Args:
            original: 原始特征
            generated: 生成特征

        Returns:
            相似度评分（0-100）
        """
        scores = []

        # 平均长度相似度
        if original["avg_length"] > 0:
            length_ratio = generated["avg_length"] / original["avg_length"]
            length_score = max(0, 100 - abs(length_ratio - 1) * 100)
            scores.append(length_score)

        # 问号使用比例相似度
        q_diff = abs(original["question_ratio"] - generated["question_ratio"])
        scores.append(max(0, 100 - q_diff * 200))

        # 感叹号使用比例相似度
        e_diff = abs(original["exclamation_ratio"] - generated["exclamation_ratio"])
        scores.append(max(0, 100 - e_diff * 200))

        if not scores:
            return 50.0

        return sum(scores) / len(scores)

    def _score_response_quality(self, response: str) -> float:
        """评估单条回复的质量。

        Args:
            response: 回复内容

        Returns:
            质量评分（0-100）
        """
        score = 70.0  # 基础分

        # 长度适中
        length = len(response)
        if 10 <= length <= 500:
            score += 10
        elif length < 5:
            score -= 20
        elif length > 1000:
            score -= 10

        # 不是空回复
        if not response.strip():
            return 0.0

        # 有实质内容
        if len(response) > 20:
            score += 5

        # 不是纯重复
        words = response.split()
        if words:
            unique_ratio = len(set(words)) / len(words)
            if unique_ratio > 0.5:
                score += 5
            elif unique_ratio < 0.2:
                score -= 15

        # 不是纯表情
        import re
        emoji_pattern = re.compile(r'[\U0001F600-\U0001F64F\U0001F300-\U0001F5FF]')
        emoji_count = len(emoji_pattern.findall(response))
        if emoji_count > 0 and len(response.replace(" ", "")) == emoji_count:
            score -= 30

        return min(max(score, 0), 100)

    def _score_coherence(
        self, user_messages: List[str], responses: List[str]
    ) -> float:
        """评估对话连贯性。

        Args:
            user_messages: 用户消息列表
            responses: 助手回复列表

        Returns:
            连贯性评分（0-100）
        """
        if len(responses) < 2:
            return 50.0

        score = 60.0

        # 检查回复是否有变化（不是重复相同内容）
        unique_responses = set(r.strip() for r in responses if r.strip())
        if len(unique_responses) == len(responses):
            score += 15
        elif len(unique_responses) == 1:
            score -= 30

        # 检查回复长度是否有合理变化
        lengths = [len(r) for r in responses]
        avg_len = sum(lengths) / len(lengths)
        if avg_len > 0:
            variance = sum((l - avg_len) ** 2 for l in lengths) / len(lengths)
            if variance > 0:
                score += 10

        # 检查回复是否与上下文相关（简单检查）
        for i, response in enumerate(responses):
            if i < len(user_messages):
                # 如果用户问了问题，回复应该有回应
                if "?" in user_messages[i] or "？" in user_messages[i]:
                    if response and len(response) > 5:
                        score += 5

        return min(max(score, 0), 100)

    def _compare_responses(self, original: str, generated: str) -> float:
        """比较原始回复和生成回复的相似度。

        Args:
            original: 原始回复
            generated: 生成回复

        Returns:
            相似度评分（0-100）
        """
        if not original or not generated:
            return 0.0

        score = 50.0

        # 长度相似度
        orig_len = len(original)
        gen_len = len(generated)
        if orig_len > 0:
            length_ratio = gen_len / orig_len
            if 0.5 <= length_ratio <= 2.0:
                score += 20
            elif 0.3 <= length_ratio <= 3.0:
                score += 10
            else:
                score -= 10

        # 语气相似度（通过标点符号）
        orig_puncts = set(c for c in original if c in "！？!?。，,.~～")
        gen_puncts = set(c for c in generated if c in "！？!?。，,.~～")
        if orig_puncts and gen_puncts:
            overlap = len(orig_puncts & gen_puncts) / len(orig_puncts | gen_puncts)
            score += overlap * 15

        # 表情使用相似度
        import re
        emoji_pattern = re.compile(r'[\U0001F600-\U0001F64F\U0001F300-\U0001F5FF]')
        orig_emoji = bool(emoji_pattern.search(original))
        gen_emoji = bool(emoji_pattern.search(generated))
        if orig_emoji == gen_emoji:
            score += 5

        # 情感倾向相似度（简单检查）
        positive_words = ["好", "棒", "喜欢", "开心", "哈哈", "不错", "赞", "good", "great", "love"]
        negative_words = ["不好", "讨厌", "烦", "差", "bad", "hate", "terrible"]

        orig_positive = any(w in original for w in positive_words)
        gen_positive = any(w in generated for w in positive_words)
        orig_negative = any(w in original for w in negative_words)
        gen_negative = any(w in generated for w in negative_words)

        if orig_positive == gen_positive and orig_negative == gen_negative:
            score += 10

        return min(max(score, 0), 100)

    def _print_report(
        self, name: str, details: Dict[str, Any], overall: float
    ) -> None:
        """打印评估报告。

        Args:
            name: 分身名称
            details: 评估详情
            overall: 综合评分
        """
        print("\n" + "=" * 50)
        print(f"  分身评估报告: {name}")
        print("=" * 50)
        print(f"  综合评分:     {overall:.1f}/100")
        print(f"  风格一致性:   {details['style_score']:.1f}/100")
        print(f"  回复质量:     {details['quality_score']:.1f}/100")
        print(f"  对话连贯性:   {details['coherence_score']:.1f}/100")
        print(f"  人格相似度:   {details['similarity_score']:.1f}/100")
        print("-" * 50)

        # 评级
        if overall >= 80:
            grade = "优秀"
        elif overall >= 60:
            grade = "良好"
        elif overall >= 40:
            grade = "一般"
        else:
            grade = "需要改进"

        print(f"  评级: {grade}")
        print("=" * 50 + "\n")

    def get_evaluations(self, persona_id: Optional[str] = None) -> List[Dict[str, Any]]:
        """获取评估历史记录。

        Args:
            persona_id: 分身ID过滤

        Returns:
            评估记录列表
        """
        return self.db.get_evaluations(persona_id)

    def get_latest_evaluation(self, persona_id: str) -> Optional[Dict[str, Any]]:
        """获取最新的评估结果。

        Args:
            persona_id: 分身ID

        Returns:
            最新评估结果或None
        """
        evaluations = self.db.get_evaluations(persona_id)
        return evaluations[0] if evaluations else None
