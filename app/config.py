"""Load and save the local parent/child config."""

from __future__ import annotations

from copy import deepcopy
from typing import Any

import yaml

from app.paths import CONFIG_EXAMPLE, CONFIG_PATH, ensure_dirs

DEFAULTS: dict[str, Any] = {
    "llm": {
        "api_key": "",
        "base_url": "https://api.deepseek.com",
        "model": "deepseek-chat",
    },
    "child": {
        "name": "小朋友",
        "grade": 6,
        "semester": "first",
        "province": "beijing",
        "textbooks": {"chinese": "部编", "math": "人教", "english": "人教PEP"},
        "promote_month": 9,
    },
    "parent": {"pin": "1234"},
    "whitelist": ["smartedu.cn", "basic.smartedu.cn", "www.smartedu.cn"],
    "speak": {
        "chinese_voice": "zh-CN-XiaoxiaoNeural",
        "english_voice": "en-US-AnaNeural",
    },
    "daily_minutes": 90,
}


def _merge(base: dict[str, Any], extra: dict[str, Any]) -> dict[str, Any]:
    out = deepcopy(base)
    for key, value in extra.items():
        if isinstance(value, dict) and isinstance(out.get(key), dict):
            out[key] = _merge(out[key], value)
        else:
            out[key] = value
    return out


def load_config() -> dict[str, Any]:
    """Return merged config from example defaults and local config.yaml."""
    ensure_dirs()
    data = deepcopy(DEFAULTS)
    if CONFIG_EXAMPLE.exists():
        loaded = yaml.safe_load(CONFIG_EXAMPLE.read_text(encoding="utf-8")) or {}
        if isinstance(loaded, dict):
            data = _merge(data, loaded)
    if CONFIG_PATH.exists():
        loaded = yaml.safe_load(CONFIG_PATH.read_text(encoding="utf-8")) or {}
        if isinstance(loaded, dict):
            data = _merge(data, loaded)
    data["child"]["grade"] = int(data["child"].get("grade") or 6)
    data["child"]["promote_month"] = int(data["child"].get("promote_month") or 9)
    data["daily_minutes"] = int(data.get("daily_minutes") or 90)
    return data


def save_config(data: dict[str, Any]) -> None:
    """Write local config.yaml. This file stays off the public repo."""
    ensure_dirs()
    CONFIG_PATH.write_text(
        yaml.safe_dump(data, allow_unicode=True, sort_keys=False),
        encoding="utf-8",
    )


def config_ready(data: dict[str, Any] | None = None) -> bool:
    """True when an API key and child name are present."""
    cfg = data or load_config()
    key = str((cfg.get("llm") or {}).get("api_key") or "").strip()
    name = str((cfg.get("child") or {}).get("name") or "").strip()
    return bool(key and name)


def grade_label(grade: int) -> str:
    """Human grade name for primary and junior high."""
    names = {
        1: "一年级",
        2: "二年级",
        3: "三年级",
        4: "四年级",
        5: "五年级",
        6: "六年级",
        7: "初一",
        8: "初二",
        9: "初三",
    }
    return names.get(int(grade), f"{grade}年级")


def semester_label(semester: str) -> str:
    """Human semester name."""
    return "下学期" if str(semester).lower() in {"second", "下", "下学期"} else "上学期"


def province_label(province: str) -> str:
    """Human province name for the first supported region."""
    mapping = {"beijing": "北京", "北京": "北京"}
    return mapping.get(str(province).lower(), str(province))
