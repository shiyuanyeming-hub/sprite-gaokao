"""测试志愿草案体检规则。"""

import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).parent.parent))

from draft_checker import (
    CheckResult,
    DraftEntry,
    check_draft_local,
    format_check_report,
)


def make_entry(school="A大学", major="计算机", city="北京",
               tuition="5000", tier="稳", note="") -> DraftEntry:
    return DraftEntry(
        school=school, major=major, city=city,
        tuition=tuition, tier=tier, note=note,
    )


class TestDraftChecker:
    """本地规则检查。"""

    def test_empty_drafts_warning(self):
        result = check_draft_local([])
        assert not result.passed
        assert any("列表为空" in w for w in result.warnings)

    def test_too_few_drafts(self):
        drafts = [make_entry(), make_entry()]
        result = check_draft_local(drafts)
        assert any("仅有 2 条" in w for w in result.warnings)

    def test_missing_safety_tier(self):
        """缺少保底档位。"""
        drafts = [
            make_entry(tier="冲"),
            make_entry(tier="稳"),
            make_entry(tier="冲"),
        ]
        result = check_draft_local(drafts)
        assert result.passed is False
        assert any("缺少" in w and "保" in w for w in result.warnings)

    def test_missing_backup_tier(self):
        """缺少垫底档位。"""
        drafts = [
            make_entry(tier="冲"),
            make_entry(tier="稳"),
            make_entry(tier="保"),
        ]
        result = check_draft_local(drafts)
        assert result.passed is False
        assert any("垫" in w for w in result.warnings)

    def test_all_same_city(self):
        """全部同一城市。"""
        drafts = [
            make_entry(city="北京"),
            make_entry(city="北京"),
            make_entry(city="北京"),
        ]
        result = check_draft_local(drafts)
        assert any("同一" in w or "集中" in w for w in result.warnings)

    def test_all_same_major(self):
        """全部同一专业。"""
        drafts = [
            make_entry(major="计算机"),
            make_entry(major="计算机"),
            make_entry(major="计算机"),
        ]
        result = check_draft_local(drafts)
        assert any("同一专业" in w for w in result.warnings)

    def test_high_tuition_vs_low_budget(self):
        """高学费但预算不足。"""
        drafts = [
            make_entry(tuition="3万/年"),
            make_entry(tuition="5000"),
            make_entry(tuition="5000"),
        ]
        result = check_draft_local(drafts, profile={"budget": "1-2 万/年"})
        assert any("学费" in w for w in result.warnings)

    def test_no_rank_warning(self):
        """未提供位次。"""
        drafts = [make_entry() for _ in range(4)]
        result = check_draft_local(drafts, profile={"budget": "不限", "rank": ""})
        assert any("位次" in w for w in result.warnings)

    def test_passed_with_complete_drafts(self):
        """完整合理的草案通过检查。"""
        drafts = [
            make_entry(tier="冲", city="北京", major="计算机"),
            make_entry(tier="稳", city="上海", major="软件工程"),
            make_entry(tier="保", city="武汉", major="电子信息"),
            make_entry(tier="垫", city="西安", major="自动化"),
        ]
        result = check_draft_local(drafts, profile={
            "budget": "不限", "rank": "5000",
        })
        assert result.passed is True
        assert len(result.warnings) == 0

    def test_mixed_cities_passes(self):
        """多城市分布通过。"""
        drafts = [
            make_entry(city="北京", major="计算机"),
            make_entry(city="上海", major="金融学"),
            make_entry(city="广州", major="电子信息"),
        ]
        result = check_draft_local(drafts)
        # 不应有城市集中警告
        city_warnings = [w for w in result.warnings if "同一" in w]
        assert len(city_warnings) == 0


class TestFormatReport:
    """测试报告格式化。"""

    def test_clean_report(self):
        result = CheckResult(passed=True, warnings=[], suggestions=[])
        report = format_check_report(result)
        assert "未发现明显问题" in report

    def test_warning_report(self):
        result = CheckResult(passed=False, warnings=["测试警告"])
        report = format_check_report(result)
        assert "警告" in report
        assert "测试警告" in report

    def test_suggestion_report(self):
        result = CheckResult(passed=True, suggestions=["测试建议"])
        report = format_check_report(result)
        assert "建议" in report
        assert "测试建议" in report


class TestDraftEntry:
    """测试 DraftEntry 数据类。"""

    def test_create_entry(self):
        d = DraftEntry(
            school="清华大学",
            major="计算机类",
            city="北京",
            tuition="8000/年",
            tier="冲",
            note="官方数据",
        )
        assert d.school == "清华大学"
        assert d.tier == "冲"
