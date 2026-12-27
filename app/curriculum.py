"""Load public curriculum outlines by subject edition, grade and semester."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import yaml

from app.config import grade_label, province_label, semester_label
from app.paths import CURRICULUM_DIR

SUBJECTS = {"chinese": "语文", "math": "数学", "english": "英语"}
CATALOG_PATH = CURRICULUM_DIR / "catalog.yaml"

EDITION_ALIASES = {
    "chinese": {
        "部编": "tongbian",
        "统编": "tongbian",
        "部编版": "tongbian",
        "统编版": "tongbian",
        "人教": "tongbian",
        "tongbian": "tongbian",
    },
    "math": {
        "人教": "renjiao",
        "人教版": "renjiao",
        "renjiao": "renjiao",
        "北师大": "beishida",
        "北师大版": "beishida",
        "beishida": "beishida",
        "北京": "beijing",
        "北京版": "beijing",
        "苏教": "sujiao",
        "苏教版": "sujiao",
        "青岛": "qingdao",
        "青岛版": "qingdao",
        "冀教": "jijiao",
        "冀教版": "jijiao",
        "西南大学": "xinan",
        "西师": "xinan",
        "华东师大": "huashi",
        "华师大": "huashi",
        "浙教": "zhejiao",
        "沪科技": "huke",
        "苏科": "huke",
        "沪教": "hujiao",
        "湘教": "xiangjiao",
    },
    "english": {
        "人教pep": "pep",
        "人教PEP": "pep",
        "人教": "pep",
        "pep": "pep",
        "外研": "waiyan",
        "外研版": "waiyan",
        "外研社": "waiyan",
        "北京": "beijing",
        "北京版": "beijing",
        "译林": "yilin",
        "沪教": "hujiao",
        "北师大": "beishida",
        "冀教": "jijiao",
        "教科": "kejiao",
        "陕旅": "shanlv",
        "川教": "chuanjiao",
        "鲁教": "lujiao",
    },
}


def load_catalog() -> dict[str, Any]:
    """Read the public region and edition catalog."""
    if not CATALOG_PATH.exists():
        return {}
    data = yaml.safe_load(CATALOG_PATH.read_text(encoding="utf-8")) or {}
    return data if isinstance(data, dict) else {}


def normalize_edition(subject: str, textbook: str) -> str:
    """Turn a parent-facing textbook name into an edition folder name."""
    raw = str(textbook or "").strip()
    aliases = EDITION_ALIASES.get(subject) or {}
    if raw in aliases:
        return aliases[raw]
    lowered = raw.lower().replace(" ", "")
    for key, value in aliases.items():
        if key.lower().replace(" ", "") == lowered:
            return value
    return lowered or "unknown"


def _semester_key(semester: str) -> str:
    return "second" if str(semester) in {"second", "下", "下学期"} else "first"


def edition_pack_dir(subject: str, edition: str, grade: int, semester: str) -> Path:
    """Return the public pack folder for one subject edition."""
    return CURRICULUM_DIR / "editions" / subject / edition / f"grade{int(grade)}" / _semester_key(semester)


def legacy_pack_dir(cfg: dict, subject: str) -> Path:
    """Old province path, kept so earlier packs still load."""
    child = cfg["child"]
    return (
        CURRICULUM_DIR
        / str(child.get("province") or "beijing")
        / f"grade{int(child.get('grade') or 6)}"
        / _semester_key(str(child.get("semester")))
        / subject
    )


def resolve_pack_dir(cfg: dict, subject: str) -> Path:
    """Prefer edition packs, then fall back to the old province path."""
    child = cfg["child"]
    textbooks = child.get("textbooks") or {}
    edition = normalize_edition(subject, str(textbooks.get(subject) or ""))
    current = edition_pack_dir(subject, edition, int(child.get("grade") or 6), str(child.get("semester")))
    if (current / "outline.md").exists():
        return current
    legacy = legacy_pack_dir(cfg, subject)
    if (legacy / "outline.md").exists():
        return legacy
    return current


def curriculum_root(cfg: dict) -> Path:
    """Return the math pack folder for the current child profile."""
    return resolve_pack_dir(cfg, "math")


def load_outlines(cfg: dict) -> str:
    """Read available subject outlines for the prompt."""
    chunks: list[str] = []
    textbooks = (cfg.get("child") or {}).get("textbooks") or {}
    for key, label in SUBJECTS.items():
        folder = resolve_pack_dir(cfg, key)
        outline = folder / "outline.md"
        practice = folder / "practice.md"
        book = textbooks.get(key) or "未指定"
        if outline.exists():
            chunks.append(f"## {label}（{book}）\n{outline.read_text(encoding='utf-8').strip()}")
        else:
            chunks.append(
                f"## {label}（{book}）\n这一册公共目录还没有，按当前年级讲解，不要超纲。请孩子对照自己的课本。"
            )
        if practice.exists():
            chunks.append(f"### {label}练习样例\n{practice.read_text(encoding='utf-8').strip()}")
    child = cfg["child"]
    header = (
        f"{province_label(child.get('province'))} "
        f"{grade_label(int(child.get('grade') or 6))} "
        f"{semester_label(str(child.get('semester')))}"
    )
    return header + "\n\n" + "\n\n".join(chunks)


def list_available() -> list[str]:
    """List curriculum packs currently in the repo."""
    found: list[str] = []
    if not CURRICULUM_DIR.exists():
        return found
    for outline in CURRICULUM_DIR.glob("editions/*/*/grade*/*/outline.md"):
        found.append(outline.parent.relative_to(CURRICULUM_DIR).as_posix())
    for outline in CURRICULUM_DIR.glob("*/*/*/*/outline.md"):
        relative = outline.parent.relative_to(CURRICULUM_DIR).as_posix()
        if not relative.startswith("editions/"):
            found.append(relative)
    return sorted(set(found))
