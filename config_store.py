"""省份规则配置加载与查询模块。

从 province_rules/ 目录加载全国 31 个省级行政区的考试规则配置，
提供按 slug/名称查询、列表获取、选科选项获取等功能。
"""

import json
import os
from pathlib import Path
from typing import Optional

import jsonschema

# 省份规则目录
RULES_DIR = Path(__file__).parent / "province_rules"
SCHEMA_PATH = RULES_DIR / "_schema.json"
INDEX_PATH = RULES_DIR / "index.json"


class ConfigStore:
    """省份规则配置存储与查询。"""

    def __init__(self) -> None:
        self._provinces: dict[str, dict] = {}  # slug -> config
        self._index: list[dict] = []
        self._schema: dict = {}
        self._loaded = False

    def _ensure_loaded(self) -> None:
        """懒加载：首次访问时加载所有配置。"""
        if self._loaded:
            return
        self._load_schema()
        self._load_index()
        self._load_all_provinces()
        self._loaded = True

    def _load_schema(self) -> None:
        with open(SCHEMA_PATH, "r", encoding="utf-8") as f:
            self._schema = json.load(f)

    def _load_index(self) -> None:
        with open(INDEX_PATH, "r", encoding="utf-8") as f:
            self._index = json.load(f)

    def _load_all_provinces(self) -> None:
        for entry in self._index:
            slug = entry["slug"]
            config_path = RULES_DIR / f"{slug}.json"
            if not config_path.exists():
                continue
            with open(config_path, "r", encoding="utf-8") as f:
                config = json.load(f)
            # 校验 schema（非阻塞：仅记录警告）
            try:
                jsonschema.validate(config, self._schema)
            except jsonschema.ValidationError as e:
                import warnings
                warnings.warn(f"省份配置 {slug}.json 校验失败: {e.message}")
            self._provinces[slug] = config

    # ---- Public API ----

    def get_province(self, slug: str) -> Optional[dict]:
        """根据 slug 获取省份配置。返回 None 如果不存在。"""
        self._ensure_loaded()
        return self._provinces.get(slug)

    def get_province_by_name(self, name: str) -> Optional[dict]:
        """根据省份名称获取配置。"""
        self._ensure_loaded()
        for config in self._provinces.values():
            if config["province_name"] == name:
                return config
        return None

    def list_provinces(self) -> list[dict]:
        """返回省份索引列表，每项含 slug、province_name、exam_mode 等。"""
        self._ensure_loaded()
        return list(self._index)

    def get_slug_for_name(self, name: str) -> Optional[str]:
        """根据省份名称获取 slug。"""
        for entry in self._index:
            if entry["province_name"] == name:
                return entry["slug"]
        return None

    def get_subject_options(self, slug: str) -> dict:
        """获取某省份的选科选项配置。

        返回格式：
        - 3+3: {"type": "3+3", "options": [...], "note": "..."}
        - 3+1+2: {"type": "3+1+2", "first": [...], "second": [...], "note": "..."}
        - 传统高考: {"type": "traditional", "divisions": ["文史类", "理工类"]}
        """
        config = self.get_province(slug)
        if not config:
            return {"type": "unknown", "error": f"未找到省份: {slug}"}

        mode = config["exam_mode"]
        subjects = config.get("subjects", {})

        if mode == "3+3":
            return {
                "type": "3+3",
                "options": subjects.get("second_subject_options", []),
                "note": subjects.get("note", ""),
            }
        elif mode == "3+1+2":
            return {
                "type": "3+1+2",
                "first": subjects.get("first_subject_options", []),
                "second": subjects.get("second_subject_options", []),
                "note": subjects.get("note", ""),
            }
        else:
            return {
                "type": "traditional",
                "divisions": config.get("division_types", ["文史类", "理工类"]),
            }

    def validate_province_config(self, slug: str) -> list[str]:
        """校验单个省份配置，返回错误列表（空列表表示通过）。"""
        self._ensure_loaded()
        config = self._provinces.get(slug)
        if not config:
            return [f"省份 {slug} 配置不存在"]

        errors: list[str] = []
        # 必填字段检查
        required = ["province_name", "exam_mode", "volunteer_unit",
                     "batches", "rank_label", "official_sources",
                     "last_reviewed_year"]
        for field in required:
            if field not in config or config[field] in (None, "", [], {}):
                errors.append(f"缺少必填字段: {field}")

        # official_sources 子字段
        sources = config.get("official_sources", {})
        if not sources.get("exam_board"):
            errors.append("缺少 official_sources.exam_board")
        if not sources.get("admission_plan"):
            errors.append("缺少 official_sources.admission_plan")

        return errors

    def validate_all(self) -> dict[str, list[str]]:
        """校验全部省份，返回 {slug: [错误列表]}。"""
        self._ensure_loaded()
        results = {}
        for slug in self._provinces:
            errs = self.validate_province_config(slug)
            if errs:
                results[slug] = errs
        return results


# 全局单例
_store: Optional[ConfigStore] = None


def get_config_store() -> ConfigStore:
    """获取全局 ConfigStore 单例。"""
    global _store
    if _store is None:
        _store = ConfigStore()
    return _store
