"""测试省份规则配置加载与校验。"""

import json
import os
import sys
from pathlib import Path

import pytest

# 确保项目根目录在 path 中
sys.path.insert(0, str(Path(__file__).parent.parent))

from config_store import ConfigStore, get_config_store


@pytest.fixture
def store():
    return ConfigStore()


class TestProvinceLoading:
    """测试所有省份配置可加载。"""

    def test_all_31_provinces_loaded(self, store):
        """31 个省份全部加载。"""
        provinces = store.list_provinces()
        assert len(provinces) == 31, f"Expected 31 provinces, got {len(provinces)}"

    def test_every_province_has_config_file(self, store):
        """索引中每个省份都有对应的 JSON 文件。"""
        for entry in store.list_provinces():
            config = store.get_province(entry["slug"])
            assert config is not None, f"Missing config for {entry['province_name']} ({entry['slug']})"

    def test_no_duplicate_slugs(self, store):
        """没有重复 slug。"""
        slugs = [p["slug"] for p in store.list_provinces()]
        assert len(slugs) == len(set(slugs)), "Duplicate slugs found"


class TestProvinceFields:
    """测试必要字段完整性。"""

    REQUIRED_FIELDS = [
        "province_name",
        "exam_mode",
        "volunteer_unit",
        "subject_requirements_supported",
        "batches",
        "rank_label",
        "official_sources",
        "last_reviewed_year",
    ]

    def test_all_provinces_have_required_fields(self, store):
        """所有省份都有必填字段。"""
        missing = []
        for entry in store.list_provinces():
            config = store.get_province(entry["slug"])
            for field in self.REQUIRED_FIELDS:
                val = config.get(field)
                if val is None or val == "" or val == []:
                    missing.append(f"{entry['province_name']}.{field}")
        assert not missing, f"Missing fields: {missing}"

    def test_all_provinces_have_official_sources(self, store):
        """所有省份都有官方来源。"""
        for entry in store.list_provinces():
            config = store.get_province(entry["slug"])
            sources = config.get("official_sources", {})
            assert sources.get("exam_board"), f"{entry['province_name']} missing exam_board"
            assert sources.get("admission_plan"), f"{entry['province_name']} missing admission_plan"

    def test_batches_not_empty(self, store):
        """每个省份的批次列表非空。"""
        for entry in store.list_provinces():
            config = store.get_province(entry["slug"])
            assert config["batches"], f"{entry['province_name']} batches is empty"

    def test_exam_mode_valid(self, store):
        """考试模式值有效。"""
        valid = {"传统高考", "3+3", "3+1+2", "其他"}
        for entry in store.list_provinces():
            config = store.get_province(entry["slug"])
            assert config["exam_mode"] in valid, (
                f"{entry['province_name']} invalid exam_mode: {config['exam_mode']}"
            )

    def test_subjects_for_new_gaokao(self, store):
        """新高考省份有选科配置。"""
        for entry in store.list_provinces():
            config = store.get_province(entry["slug"])
            if config["exam_mode"] in ("3+3", "3+1+2"):
                subjects = config.get("subjects", {})
                assert subjects, f"{entry['province_name']} missing subjects config"
                assert "note" in subjects, f"{entry['province_name']} subjects missing note"


class TestIndex:
    """测试索引一致性。"""

    def test_index_matches_files(self, store):
        """索引与文件列表一致。"""
        rules_dir = Path(__file__).parent.parent / "province_rules"
        index_slugs = {p["slug"] for p in store.list_provinces()}
        file_slugs = {
            f.stem for f in rules_dir.glob("*.json")
            if not f.name.startswith("_") and f.name != "index.json"
        }
        assert index_slugs == file_slugs, (
            f"Index slugs differ from files: {index_slugs ^ file_slugs}"
        )


class TestSubjectOptions:
    """测试 get_subject_options 方法。"""

    def test_3_plus_3_mode(self, store):
        beijing = store.get_subject_options("beijing")
        assert beijing["type"] == "3+3"
        assert len(beijing["options"]) == 6

    def test_3_plus_1_plus_2_mode(self, store):
        hebei = store.get_subject_options("hebei")
        assert hebei["type"] == "3+1+2"
        assert len(hebei["first"]) == 2  # 物理/历史
        assert len(hebei["second"]) == 4

    def test_traditional_mode(self, store):
        henan = store.get_subject_options("henan")
        assert henan["type"] == "traditional"
        assert "divisions" in henan
        assert "文史类" in henan["divisions"]
