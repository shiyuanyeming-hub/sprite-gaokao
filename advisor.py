"""AI 模型调用层 —— 多 provider 抽象，默认 DeepSeek。

支持四种模型 provider：
- DeepSeek（默认，极低成本，¥0.008/次）
- Anthropic Claude（高质量备选）
- Ollama 本地模型（零成本）
- OpenAI（备选）

用法：
    from advisor import get_advisor
    advisor = get_advisor()  # 通过 LLM_PROVIDER 环境变量选择
    report = advisor.generate(profile, province_rules)
"""

from __future__ import annotations

import json
import logging
import os
from abc import ABC, abstractmethod
from pathlib import Path
from typing import Optional

import jsonschema

logger = logging.getLogger(__name__)

# ---- JSON Schema for AI output validation ----
REPORT_SCHEMA: dict = {
    "type": "object",
    "required": [
        "positioning", "strategy", "major_advice",
        "city_advice", "risk_warnings", "verification_checklist"
    ],
    "properties": {
        "positioning": {
            "type": "object",
            "required": ["summary", "confidence"],
            "properties": {
                "summary": {"type": "string"},
                "score_range": {"type": "string"},
                "competitive_level": {"type": "string"},
                "confidence": {"type": "string", "enum": ["low", "medium", "high"]},
            },
        },
        "strategy": {
            "type": "object",
            "required": ["rush", "match", "safe", "backup"],
            "properties": {
                "rush": {"type": "array", "items": {"type": "string"}},
                "match": {"type": "array", "items": {"type": "string"}},
                "safe": {"type": "array", "items": {"type": "string"}},
                "backup": {"type": "array", "items": {"type": "string"}},
            },
        },
        "major_advice": {
            "type": "array",
            "items": {
                "type": "object",
                "required": ["direction", "fit_reason", "risk"],
                "properties": {
                    "direction": {"type": "string"},
                    "fit_reason": {"type": "string"},
                    "market_outlook": {"type": "string"},
                    "risk": {"type": "string"},
                    "verification_needed": {"type": "string"},
                },
            },
        },
        "city_advice": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "city_or_region": {"type": "string"},
                    "reason": {"type": "string"},
                    "caveat": {"type": "string"},
                },
            },
        },
        "risk_warnings": {"type": "array", "items": {"type": "string"}},
        "verification_checklist": {"type": "array", "items": {"type": "string"}},
    },
}

# Fallback report template when AI fails
FALLBACK_REPORT: dict = {
    "positioning": {
        "summary": "无法生成分析报告",
        "score_range": "未知",
        "competitive_level": "未知",
        "confidence": "low",
    },
    "strategy": {
        "rush": [],
        "match": [],
        "safe": [],
        "backup": [],
    },
    "major_advice": [],
    "city_advice": [],
    "risk_warnings": ["AI 分析暂时不可用，请稍后重试"],
    "verification_checklist": [
        "登录本省教育考试院官网，查看历年录取数据和一分一段表",
        "查看目标院校当年招生章程中的录取规则和专业要求",
        "通过阳光高考网 (gaokao.chsi.com.cn) 查询院校和专业信息",
    ],
}

# Path to system prompt
PROMPT_DIR = Path(__file__).parent / "prompts"


def _load_system_prompt() -> str:
    """加载系统提示词文件。"""
    prompt_path = PROMPT_DIR / "advisor_system_prompt.md"
    if prompt_path.exists():
        return prompt_path.read_text(encoding="utf-8")
    logger.warning("System prompt file not found, using embedded fallback")
    return "你是一个高考志愿分析助手。请输出结构化JSON。"


# ============================================================
#  Abstract Base
# ============================================================


class BaseAdvisor(ABC):
    """AI 顾问抽象基类。"""

    @abstractmethod
    def generate(self, profile: dict, province_rules: dict) -> dict:
        """生成志愿分析报告。

        Args:
            profile: 考生画像 {
                province, year, score, rank, division_or_subjects,
                batch, budget, accept_private, accept_sino_foreign,
                city_preference, major_preference, career_goal
            }
            province_rules: 省份规则配置 dict

        Returns:
            结构化分析报告 dict（符合 REPORT_SCHEMA）
        """
        ...

    def _build_user_message(self, profile: dict, province_rules: dict) -> str:
        """将考生画像和省份规则拼接为用户消息。"""
        parts = [
            f"## 省份规则",
            f"- 省份：{province_rules.get('province_name', '未知')}",
            f"- 考试模式：{province_rules.get('exam_mode', '未知')}",
            f"- 志愿单位：{province_rules.get('volunteer_unit', '未知')}",
            f"- 批次设置：{', '.join(province_rules.get('batches', []))}",
            f"- 省份特殊规则：{province_rules.get('notes', '无')}",
            "",
            f"## 考生画像",
            f"- 高考年份：{profile.get('year', '未知')}",
            f"- 分数：{profile.get('score') or '未提供'}",
            f"- 位次/排名：{profile.get('rank') or '未提供（请务必在核验清单中强调位次重要性）'}",
            f"- 科类/选科：{profile.get('division_or_subjects', '未提供')}",
            f"- 批次：{profile.get('batch', '未指定')}",
            f"- 家庭预算：{profile.get('budget', '未提供')}",
            f"- 接受民办院校：{profile.get('accept_private', False)}",
            f"- 接受中外合作：{profile.get('accept_sino_foreign', False)}",
            f"- 城市偏好：{profile.get('city_preference') or '无特定偏好'}",
            f"- 专业偏好：{profile.get('major_preference') or '无特定偏好'}",
            f"- 就业倾向：{profile.get('career_goal') or '未提供'}",
            "",
            "请基于以上信息，按照系统提示词中的框架和 JSON 格式，生成志愿分析报告。",
            "只输出 JSON，不要输出其他任何内容。",
        ]
        return "\n".join(parts)


# ============================================================
#  DeepSeek Adapter (default, cheapest)
# ============================================================


class DeepSeekAdvisor(BaseAdvisor):
    """DeepSeek API 适配器（兼容 OpenAI SDK）。

    成本：约 ¥0.008/次（~4000 tokens）
    """

    def __init__(self) -> None:
        self._api_key = os.getenv("DEEPSEEK_API_KEY", "")
        self._base_url = os.getenv(
            "DEEPSEEK_BASE_URL", "https://api.deepseek.com/v1"
        )
        self._model = os.getenv("DEEPSEEK_MODEL", "deepseek-chat")
        self._system_prompt = _load_system_prompt()

    def generate(self, profile: dict, province_rules: dict) -> dict:
        if not self._api_key:
            logger.warning("DEEPSEEK_API_KEY not set, returning fallback")
            return FALLBACK_REPORT

        try:
            from openai import OpenAI
        except ImportError:
            logger.error("openai SDK not installed")
            return FALLBACK_REPORT

        client = OpenAI(api_key=self._api_key, base_url=self._base_url)
        user_message = self._build_user_message(profile, province_rules)

        try:
            response = client.chat.completions.create(
                model=self._model,
                messages=[
                    {"role": "system", "content": self._system_prompt},
                    {"role": "user", "content": user_message},
                ],
                response_format={"type": "json_object"},
                temperature=0.3,
                max_tokens=2000,
            )
            raw = response.choices[0].message.content or ""
            return _parse_and_validate(raw)
        except Exception as e:
            logger.error(f"DeepSeek API error: {e}")
            return FALLBACK_REPORT


# ============================================================
#  Anthropic Adapter (high quality)
# ============================================================


class AnthropicAdvisor(BaseAdvisor):
    """Anthropic Claude 适配器。

    成本：约 $0.006-0.02/次（取决于模型）
    """

    def __init__(self) -> None:
        self._api_key = os.getenv("ANTHROPIC_API_KEY", "")
        self._model = os.getenv("ANTHROPIC_MODEL", "claude-sonnet-4-6")
        self._system_prompt = _load_system_prompt()

    def generate(self, profile: dict, province_rules: dict) -> dict:
        if not self._api_key:
            logger.warning("ANTHROPIC_API_KEY not set, returning fallback")
            return FALLBACK_REPORT

        try:
            import anthropic
        except ImportError:
            logger.error("anthropic SDK not installed")
            return FALLBACK_REPORT

        client = anthropic.Anthropic(api_key=self._api_key)
        user_message = self._build_user_message(profile, province_rules)

        try:
            response = client.messages.create(
                model=self._model,
                max_tokens=2000,
                system=self._system_prompt,
                messages=[{"role": "user", "content": user_message}],
                temperature=0.3,
            )
            raw = ""
            for block in response.content:
                if block.type == "text":
                    raw += block.text
            return _parse_and_validate(raw)
        except Exception as e:
            logger.error(f"Anthropic API error: {e}")
            return FALLBACK_REPORT


# ============================================================
#  Ollama Adapter (local, zero cost)
# ============================================================


class OllamaAdvisor(BaseAdvisor):
    """本地 Ollama 适配器（零成本）。

    需要本地运行 Ollama 服务。
    推荐模型：qwen2.5:7b 或 qwen2.5:14b
    """

    def __init__(self) -> None:
        self._base_url = os.getenv("OLLAMA_BASE_URL", "http://localhost:11434")
        self._model = os.getenv("OLLAMA_MODEL", "qwen2.5:7b")
        self._system_prompt = _load_system_prompt()

    def generate(self, profile: dict, province_rules: dict) -> dict:
        user_message = self._build_user_message(profile, province_rules)
        full_prompt = (
            f"{self._system_prompt}\n\n"
            f"---\n\n"
            f"{user_message}\n\n"
            "只输出 JSON，不要输出其他任何内容。"
        )

        try:
            from openai import OpenAI
        except ImportError:
            logger.error("openai SDK not installed")
            return FALLBACK_REPORT

        client = OpenAI(
            base_url=f"{self._base_url}/v1",
            api_key="ollama",  # Ollama 不需要真实 key
        )

        try:
            response = client.chat.completions.create(
                model=self._model,
                messages=[{"role": "user", "content": full_prompt}],
                temperature=0.3,
                max_tokens=2000,
            )
            raw = response.choices[0].message.content or ""
            return _parse_and_validate(raw)
        except Exception as e:
            logger.error(f"Ollama API error: {e}")
            return FALLBACK_REPORT


# ============================================================
#  OpenAI Adapter
# ============================================================


class OpenAIAdvisor(BaseAdvisor):
    """OpenAI API 适配器。"""

    def __init__(self) -> None:
        self._api_key = os.getenv("OPENAI_API_KEY", "")
        self._model = os.getenv("OPENAI_MODEL", "gpt-4o-mini")
        self._system_prompt = _load_system_prompt()

    def generate(self, profile: dict, province_rules: dict) -> dict:
        if not self._api_key:
            logger.warning("OPENAI_API_KEY not set, returning fallback")
            return FALLBACK_REPORT

        try:
            from openai import OpenAI
        except ImportError:
            logger.error("openai SDK not installed")
            return FALLBACK_REPORT

        client = OpenAI(api_key=self._api_key)
        user_message = self._build_user_message(profile, province_rules)

        try:
            response = client.chat.completions.create(
                model=self._model,
                messages=[
                    {"role": "system", "content": self._system_prompt},
                    {"role": "user", "content": user_message},
                ],
                response_format={"type": "json_object"},
                temperature=0.3,
                max_tokens=2000,
            )
            raw = response.choices[0].message.content or ""
            return _parse_and_validate(raw)
        except Exception as e:
            logger.error(f"OpenAI API error: {e}")
            return FALLBACK_REPORT


# ============================================================
#  JSON Parsing & Validation
# ============================================================


def _parse_and_validate(raw: str) -> dict:
    """解析 AI 输出的 JSON 字符串，校验 schema，失败时返回 fallback。"""
    # 尝试提取 JSON（处理模型偶尔包裹 markdown code block 的情况）
    raw = raw.strip()
    if raw.startswith("```"):
        # 去掉 markdown code block
        lines = raw.split("\n")
        if lines[0].startswith("```"):
            lines = lines[1:]
        if lines and lines[-1].strip() == "```":
            lines = lines[:-1]
        raw = "\n".join(lines)

    try:
        report = json.loads(raw)
    except json.JSONDecodeError as e:
        logger.warning(f"JSON parse failed: {e}")
        return dict(FALLBACK_REPORT)

    # Schema 校验（非阻塞：尽可能保留已解析的数据）
    try:
        jsonschema.validate(report, REPORT_SCHEMA)
    except jsonschema.ValidationError as e:
        logger.warning(f"Report schema validation failed: {e.message}")
        # 合并 fallback 以补全缺失字段
        merged = dict(FALLBACK_REPORT)
        merged.update(report)
        return merged

    return report


# ============================================================
#  Factory
# ============================================================

_ADVISOR_REGISTRY: dict[str, type[BaseAdvisor]] = {
    "deepseek": DeepSeekAdvisor,
    "anthropic": AnthropicAdvisor,
    "ollama": OllamaAdvisor,
    "openai": OpenAIAdvisor,
}


def get_advisor(provider: Optional[str] = None) -> BaseAdvisor:
    """工厂函数：通过 provider 名称或 LLM_PROVIDER 环境变量获取 advisor 实例。

    Args:
        provider: 可选，直接指定 provider 名称。
                  省略时读取环境变量 LLM_PROVIDER，默认为 "deepseek"。

    Returns:
        BaseAdvisor 实例
    """
    if provider is None:
        provider = os.getenv("LLM_PROVIDER", "deepseek")

    provider = provider.lower().strip()
    advisor_cls = _ADVISOR_REGISTRY.get(provider)
    if advisor_cls is None:
        logger.warning(
            f"Unknown provider '{provider}', falling back to deepseek. "
            f"Available: {list(_ADVISOR_REGISTRY.keys())}"
        )
        advisor_cls = DeepSeekAdvisor

    return advisor_cls()


def get_available_providers() -> list[str]:
    """返回所有可用的 provider 名称列表。"""
    return list(_ADVISOR_REGISTRY.keys())
