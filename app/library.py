"""Parent-provided local study files. These never go into the public repo."""

from __future__ import annotations

from pathlib import Path

from app.paths import LIBRARY_DIR, ensure_dirs

SKIP_NAMES = {".gitkeep", "把资料放这里.txt"}


def list_library(limit: int = 40) -> list[Path]:
    """Return study files the parent placed in library/."""
    ensure_dirs()
    files: list[Path] = []
    for path in sorted(LIBRARY_DIR.rglob("*")):
        if path.is_file() and path.name not in SKIP_NAMES:
            files.append(path)
        if len(files) >= limit:
            break
    return files


def find_library_item(query: str) -> Path | None:
    """Find one library file or folder by a loose name match."""
    needle = (query or "").strip().lower()
    if not needle:
        return None
    ensure_dirs()
    candidates = [LIBRARY_DIR, *LIBRARY_DIR.rglob("*")]
    for path in candidates:
        if path.name in SKIP_NAMES:
            continue
        if needle in path.name.lower() or needle in str(path.relative_to(LIBRARY_DIR)).lower():
            return path
    return None


def describe_library() -> str:
    """Short listing for the child or parent."""
    files = list_library()
    if not files:
        return "资料文件夹还是空的。请家长把课本、听力或作业放到 library 文件夹。"
    lines = [str(path.relative_to(LIBRARY_DIR)) for path in files]
    return "现在可以打开的资料：\n" + "\n".join(lines)
