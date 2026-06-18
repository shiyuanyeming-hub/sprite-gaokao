"""志愿草案本地体检规则引擎。

所有检查均为纯 Python 本地计算，不产生 API 费用。
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Optional


@dataclass
class DraftEntry:
    """单条志愿草案。"""
    school: str
    major: str
    city: str
    tuition: str       # 如 "5000-8000/年"
    tier: str          # 冲/稳/保/垫
    note: str = ""


@dataclass
class CheckResult:
    """体检结果。"""
    passed: bool = True
    warnings: list[str] = field(default_factory=list)
    suggestions: list[str] = field(default_factory=list)
    details: dict = field(default_factory=dict)


def check_draft_local(
    drafts: list[DraftEntry],
    profile: Optional[dict] = None,
) -> CheckResult:
    """对志愿草案列表执行本地规则体检。

    Args:
        drafts: 志愿草案列表
        profile: 考生画像（可选，用于预算对比等）

    Returns:
        CheckResult 包含所有警告和建议
    """
    result = CheckResult()
    profile = profile or {}

    if not drafts:
        result.passed = False
        result.warnings.append("草案列表为空，无法进行体检。请添加至少 3 条志愿。")
        return result

    # — 1. 数量检查 —
    if len(drafts) < 3:
        result.warnings.append(
            f"草案仅有 {len(drafts)} 条志愿，建议至少添加 4-6 条以覆盖冲稳保垫各档位。"
        )

    # — 2. 档位覆盖检查 —
    tiers_present = {d.tier for d in drafts}
    for required_tier in ["保", "垫"]:
        if required_tier not in tiers_present:
            result.warnings.append(
                f"缺少「{required_tier}」档位志愿。即使分数很有把握，也应保留至少 1 条保底或垫底选项，"
                "以防当年录取线异常波动或退档风险。"
            )
            result.passed = False
        # 检查是否有"垫"但没有"保"
        if "垫" in tiers_present and "保" not in tiers_present:
            result.warnings.append(
                "有「垫」但缺少「保」档位。建议在稳妥线和底线之间增加一条保底志愿作为缓冲。"
            )
            result.passed = False

    # — 3. 城市集中度检查 —
    cities = [d.city for d in drafts if d.city and d.city != "未知"]
    if len(cities) >= 3 and len(set(cities)) == 1:
        result.warnings.append(
            f"所有志愿集中在同一个城市（{cities[0]}）。"
            "如果该城市某批次投档线整体偏高，可能导致全部脱档。建议分散到至少 2-3 个不同城市。"
        )

    # — 4. 专业集中度检查 —
    majors = [d.major for d in drafts if d.major]
    major_lower = [m.lower().strip() for m in majors]
    unique_majors = len(set(major_lower))
    if len(drafts) >= 3 and unique_majors == 1:
        result.warnings.append(
            "所有志愿集中在同一专业方向。如果该专业今年报考热度异常升高，可能导致全部志愿失效。"
            "建议增加 1-2 个相关但不同的专业方向作为备选。"
        )
    elif len(drafts) >= 5 and unique_majors <= 2:
        result.suggestions.append(
            "专业方向较为集中，建议考虑增加 1 个相关备选方向以分散风险。"
        )

    # — 5. 学费风险检查 —
    high_tuition_keywords = ["万", "W", "w"]
    budget = profile.get("budget", "")
    has_high_tuition = any(
        any(kw in (d.tuition or "") for kw in high_tuition_keywords)
        for d in drafts
    )
    if has_high_tuition and ("不限" not in budget and "10 万" not in budget):
        result.warnings.append(
            "草案中存在学费较高的志愿（含'万'字样），但家庭预算未选择"
            "「不限」或「10 万以上」。请确认学费在承受范围内，并注意中外合作和民办院校的学费。"
        )

    private_keywords = ["民办", "学院"]
    has_private = any(
        any(kw in d.school for kw in private_keywords)
        for d in drafts
    )
    if has_private and not profile.get("accept_private"):
        result.suggestions.append(
            "草案中可能包含民办院校（校名含'民办'或'学院'），但画像中未勾选'可接受民办院校'。"
            "请确认您对民办院校的接受度。"
        )

    # — 6. 核验缺口检查 —
    has_rank = bool(profile.get("rank"))
    if not has_rank:
        result.warnings.append(
            "未提供位次/排名信息。分数在各省的排名每年都会变化，"
            "位次是比分数更准确的定位依据。建议查询本省当年一分一段表后补充位次。"
        )

    # 7. 梯度连续性检查（粗略：确保每个档位至少有 1 条）
    tier_counts = {}
    for d in drafts:
        tier_counts[d.tier] = tier_counts.get(d.tier, 0) + 1
    for tier in ["冲", "稳", "保", "垫"]:
        count = tier_counts.get(tier, 0)
        if count == 0:
            continue
        # 建议每个档位不超过总数 50%
        if count > len(drafts) * 0.5:
            result.suggestions.append(
                f"「{tier}」档位有 {count} 条志愿（占比 {count/len(drafts)*100:.0f}%），"
                "建议更均匀地分布在冲/稳/保/垫各档位。"
            )

    result.details = {
        "total_drafts": len(drafts),
        "tiers_present": sorted(tiers_present),
        "unique_cities": len(set(cities)) if cities else 0,
        "unique_majors": unique_majors,
        "tier_counts": tier_counts,
    }

    return result


def format_check_report(result: CheckResult) -> str:
    """将体检结果格式化为 Markdown 字符串。"""
    lines = ["### 📋 草案体检报告", ""]

    if result.passed and not result.warnings and not result.suggestions:
        lines.append("✅ 未发现明显问题。建议仍进行 AI 综合点评和官方核验。")
        return "\n".join(lines)

    if result.passed and not result.warnings:
        lines.append("✅ 未发现严重问题。")

    if result.warnings:
        lines.append("#### ⚠️ 警告")
        for w in result.warnings:
            lines.append(f"- ⚠️ {w}")
        lines.append("")

    if result.suggestions:
        lines.append("#### 💡 建议")
        for s in result.suggestions:
            lines.append(f"- {s}")
        lines.append("")

    if result.details:
        d = result.details
        lines.append("#### 📊 概览")
        lines.append(f"- 志愿数量：{d.get('total_drafts', 0)}")
        lines.append(f"- 覆盖档位：{', '.join(d.get('tiers_present', []))}")
        lines.append(f"- 城市数量：{d.get('unique_cities', 0)}")
        lines.append(f"- 专业方向数：{d.get('unique_majors', 0)}")
        tier_str = " | ".join(
            f"{t}: {c}条" for t, c in d.get("tier_counts", {}).items()
        )
        lines.append(f"- 档位分布：{tier_str}")

    return "\n".join(lines)
