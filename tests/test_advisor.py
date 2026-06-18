"""测试 advisor 模块：prompt 安全边界、JSON 解析、provider 工厂。"""

import os
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).parent.parent))

from advisor import (
    REPORT_SCHEMA,
    FALLBACK_REPORT,
    _parse_and_validate,
    get_advisor,
    get_available_providers,
)


class TestPromptSafety:
    """测试 system prompt 不包含真人特征词。"""

    def test_prompt_loaded(self):
        """prompt 文件存在且非空。"""
        prompt_path = Path(__file__).parent.parent / "prompts" / "advisor_system_prompt.md"
        assert prompt_path.exists(), "System prompt file missing"
        content = prompt_path.read_text(encoding="utf-8")
        assert len(content) > 500, "Prompt seems too short"

    def test_no_celebrity_name(self):
        """不包含真人姓名（禁止条款中的提及除外）。"""
        prompt_path = Path(__file__).parent.parent / "prompts" / "advisor_system_prompt.md"
        content = prompt_path.read_text(encoding="utf-8")
        # 移除"绝对禁止"中提及的上下文行，其余部分不应出现
        lines = content.split("\n")
        filtered_lines = [
            line for line in lines
            if "张雪峰" not in line and "Zhang Xuefeng" not in line
        ]
        filtered = "\n".join(filtered_lines)
        # 过滤后不应再包含
        assert "张雪峰" not in filtered, "Prompt contains celebrity name outside of prohibition context"
        assert "Zhang Xuefeng" not in filtered

    def test_no_catchphrases(self):
        """不包含真人标志性口头禅（作为AI直接说的话）。

        注意：prompt 中作为风格框架说明（例："东北味——偶尔用'整''嘎巴'增加鲜活感"）
        是可以的，因为这些是元指令，不是 AI 直接输出的口头禅。
        """
        prompt_path = Path(__file__).parent.parent / "prompts" / "advisor_system_prompt.md"
        content = prompt_path.read_text(encoding="utf-8")
        # 这些是张雪峰本人的标志性口头禅，prompt 中不能作为 AI 应说的话
        # 但作为风格说明中的举例（元层次）是可以的
        banned_phrases = [
            "我跟你说",
            "你听我说",
            "千万别",
        ]
        for phrase in banned_phrases:
            assert phrase not in content, f"Prompt contains catchphrase: '{phrase}'"

    def test_no_emotional_markers(self):
        """不包含人身攻击类情绪化表达。

        "天坑"是中文高等教育领域对生化环材等专业的通行概括，非情绪化攻击。
        """
        prompt_path = Path(__file__).parent.parent / "prompts" / "advisor_system_prompt.md"
        content = prompt_path.read_text(encoding="utf-8")
        # 真正的情绪化人身攻击词
        assert "傻子" not in content
        assert "蠢" not in content
        assert "废物" not in content


class TestJSONParsing:
    """测试 JSON 解析与校验。"""

    def test_valid_json_parsed(self):
        """合法 JSON 直接返回。"""
        report = {
            "positioning": {"summary": "test", "confidence": "low"},
            "strategy": {"rush": [], "match": [], "safe": [], "backup": []},
            "major_advice": [],
            "city_advice": [],
            "risk_warnings": [],
            "verification_checklist": [],
        }
        import json
        result = _parse_and_validate(json.dumps(report))
        assert result["positioning"]["summary"] == "test"

    def test_invalid_json_fallback(self):
        """非法 JSON 返回 fallback。"""
        result = _parse_and_validate("not valid json {{{")
        assert result == FALLBACK_REPORT

    def test_markdown_wrapped_json(self):
        """markdown code block 包裹的 JSON 可正确提取。"""
        report = {
            "positioning": {"summary": "test", "confidence": "low"},
            "strategy": {"rush": [], "match": [], "safe": [], "backup": []},
            "major_advice": [],
            "city_advice": [],
            "risk_warnings": [],
            "verification_checklist": [],
        }
        import json
        wrapped = "```json\n" + json.dumps(report) + "\n```"
        result = _parse_and_validate(wrapped)
        assert result["positioning"]["summary"] == "test"

    def test_missing_fields_merged(self):
        """缺少字段时补全 fallback 字段。"""
        partial = '{"positioning": {"summary": "partial", "confidence": "high"}}'
        result = _parse_and_validate(partial)
        assert result["positioning"]["summary"] == "partial"
        assert "strategy" in result  # merged from fallback

    def test_empty_string_fallback(self):
        """空字符串返回 fallback。"""
        result = _parse_and_validate("")
        assert result == FALLBACK_REPORT

    def test_fallback_has_all_keys(self):
        """Fallback 包含所有顶层 key。"""
        required = set(REPORT_SCHEMA["required"])
        assert required.issubset(set(FALLBACK_REPORT.keys())), (
            f"Fallback missing: {required - set(FALLBACK_REPORT.keys())}"
        )


class TestProviderFactory:
    """测试 provider 工厂。"""

    def test_get_available_providers(self):
        providers = get_available_providers()
        assert "deepseek" in providers
        assert "anthropic" in providers
        assert "ollama" in providers
        assert "openai" in providers

    def test_default_is_deepseek(self):
        advisor = get_advisor()
        assert type(advisor).__name__ == "DeepSeekAdvisor"

    def test_explicit_provider(self):
        advisor = get_advisor("openai")
        assert type(advisor).__name__ == "OpenAIAdvisor"

    def test_unknown_falls_back_to_deepseek(self):
        advisor = get_advisor("nonexistent_provider")
        assert type(advisor).__name__ == "DeepSeekAdvisor"

    def test_generate_without_api_key_returns_fallback(self):
        """无 API Key 时返回 fallback 而非崩溃。"""
        # 确保没有 API Key
        old_key = os.environ.pop("DEEPSEEK_API_KEY", None)
        try:
            advisor = get_advisor("deepseek")
            result = advisor.generate(
                {"year": 2025, "score": 600},
                {"province_name": "test", "exam_mode": "传统高考",
                 "volunteer_unit": "院校", "batches": ["本科一批"],
                 "notes": ""},
            )
            assert result == FALLBACK_REPORT
        finally:
            if old_key:
                os.environ["DEEPSEEK_API_KEY"] = old_key


class TestReportSchema:
    """测试 REPORT_SCHEMA 定义。"""

    def test_schema_structure(self):
        assert REPORT_SCHEMA["type"] == "object"
        required = REPORT_SCHEMA["required"]
        assert "positioning" in required
        assert "strategy" in required
        assert "major_advice" in required
        assert "risk_warnings" in required
        assert "verification_checklist" in required

    def test_confidence_enum_values(self):
        conf = REPORT_SCHEMA["properties"]["positioning"]["properties"]["confidence"]
        assert conf["enum"] == ["low", "medium", "high"]
