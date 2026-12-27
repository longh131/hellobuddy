"""Learning-safe actions: library, whitelist pages, screen OCR, reminders."""

from __future__ import annotations

import os
import webbrowser
from datetime import datetime, timedelta
from pathlib import Path

from app.library import describe_library, find_library_item
from app.paths import DATA_DIR, LIBRARY_DIR
from app.store import Store
from app.whitelist import allowed


def open_library_item(query: str) -> str:
    """Open a parent-provided study file with the Windows default app."""
    target = find_library_item(query)
    if target is None:
        return "没有找到这份资料。可以说“看看有哪些资料”。\n" + describe_library()
    try:
        os.startfile(target)  # type: ignore[attr-defined]
    except Exception as exc:  # noqa: BLE001
        return f"找到了 {target.name}，但打开失败：{exc}"
    return f"已经打开：{target.relative_to(LIBRARY_DIR) if target != LIBRARY_DIR else '资料文件夹'}"


def open_whitelist_url(url: str, whitelist: list[str]) -> str:
    """Open a URL only when the parent whitelist allows it."""
    raw = (url or "").strip()
    if not raw:
        return "请告诉我要打开哪个网站。"
    if not raw.startswith(("http://", "https://")):
        raw = "https://" + raw
    if not allowed(raw, whitelist):
        return "这个网站不在家长白名单里。请家长输入“家长”，再把它加进去。"
    webbrowser.open(raw)
    return f"已经打开白名单网站：{raw}"


def look_at_screen() -> str:
    """Capture the screen and OCR it for homework help."""
    try:
        import mss
        from PIL import Image
    except Exception:
        return "这台电脑还不能截屏。"
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    shot = DATA_DIR / "screen.png"
    try:
        with mss.mss() as camera:
            raw = camera.grab(camera.monitors[1])
            image = Image.frombytes("RGB", raw.size, raw.bgra, "raw", "BGRX")
            image.save(shot)
    except Exception as exc:  # noqa: BLE001
        return f"截屏失败：{exc}"
    return ocr_image(shot)


def ocr_image(path: Path) -> str:
    """Read text from a homework photo or screenshot."""
    try:
        from rapidocr_onnxruntime import RapidOCR
    except Exception:
        return f"图片在 {path}，但这台电脑还不能识字。"
    try:
        engine = RapidOCR()
        result, _ = engine(str(path))
    except Exception as exc:  # noqa: BLE001
        return f"识图失败：{exc}"
    lines = []
    for item in result or []:
        if len(item) >= 2:
            lines.append(str(item[1]))
    text = "\n".join(lines).strip()
    return text or "图上没有认出文字。可以把题目拍清楚一点。"


def parse_reminder(text: str) -> tuple[str, str] | None:
    """Parse phrases like 十分钟后提醒我复习."""
    blob = text or ""
    if "提醒" not in blob:
        return None
    minutes = 10
    if "分钟" in blob:
        digits = "".join(ch for ch in blob.split("分钟")[0][-3:] if ch.isdigit())
        if digits:
            minutes = max(1, min(int(digits), 180))
        elif "二十" in blob:
            minutes = 20
        elif "三十" in blob:
            minutes = 30
        elif "十五" in blob:
            minutes = 15
        elif "五" in blob:
            minutes = 5
    due = datetime.now().astimezone() + timedelta(minutes=minutes)
    note = blob.split("提醒我", 1)[-1].strip() or "复习一会儿"
    return due.isoformat(timespec="seconds"), f"{minutes}分钟后：{note}"


def save_mistake_from_text(store: Store, text: str) -> str:
    """Save a wrong question from the child's words."""
    subject = "综合"
    if "数学" in text:
        subject = "数学"
    elif "语文" in text:
        subject = "语文"
    elif "英语" in text:
        subject = "英语"
    store.add_mistake(subject, text, "孩子要求记下")
    return "记下了。之后可以说“我错过哪些题”。"
