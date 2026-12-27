"""Load public curriculum outlines by province, grade, semester and subject."""

from __future__ import annotations

from pathlib import Path

from app.config import grade_label, province_label, semester_label
from app.paths import CURRICULUM_DIR

SUBJECTS = {"chinese": "语文", "math": "数学", "english": "英语"}


def curriculum_root(cfg: dict) -> Path:
    """Return the folder for the current child profile."""
    child = cfg["child"]
    semester = "second" if str(child.get("semester")) in {"second", "下", "下学期"} else "first"
    return (
        CURRICULUM_DIR
        / str(child.get("province") or "beijing")
        / f"grade{int(child.get('grade') or 6)}"
        / semester
    )


def load_outlines(cfg: dict) -> str:
    """Read available subject outlines for the prompt."""
    root = curriculum_root(cfg)
    chunks: list[str] = []
    textbooks = (cfg.get("child") or {}).get("textbooks") or {}
    for key, label in SUBJECTS.items():
        folder = root / key
        outline = folder / "outline.md"
        practice = folder / "practice.md"
        book = textbooks.get(key) or "未指定"
        if outline.exists():
            chunks.append(f"## {label}（{book}）\n{outline.read_text(encoding='utf-8').strip()}")
        else:
            chunks.append(f"## {label}（{book}）\n这一册公共目录还没有，按当前年级讲解，不要超纲。")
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
    for outline in CURRICULUM_DIR.glob("*/*/*/*/outline.md"):
        found.append(outline.parent.relative_to(CURRICULUM_DIR).as_posix())
    return sorted(found)
