"""Hello Buddy entry: setup, self-check, chat loop."""

from __future__ import annotations

import argparse
import os
import sys
import threading
import time
from datetime import datetime

from app.config import config_ready, grade_label, load_config, province_label, semester_label
from app.curriculum import list_available
from app.llm import LLM
from app.models import download_models
from app.paths import CONFIG_PATH, ensure_dirs
from app.setup_wizard import run_setup
from app.store import Store
from app.tutor import Tutor
from app.voice import Voice, looks_like_wake, strip_wake


def _stdio() -> None:
    os.environ.setdefault("PYTHONUTF8", "1")
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    if hasattr(sys.stdin, "reconfigure"):
        sys.stdin.reconfigure(encoding="utf-8", errors="replace")


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="你好阿乐 Hello Buddy")
    parser.add_argument("--setup", action="store_true", help="首次设置")
    parser.add_argument("--download-models", action="store_true", help="下载语音识别模型")
    parser.add_argument("--self-check", action="store_true", help="检查安装是否完整")
    parser.add_argument("--text-only", action="store_true", help="只打字，不听麦克风")
    return parser.parse_args(argv)


def self_check() -> int:
    """Print a parent-readable health report."""
    ensure_dirs()
    cfg = load_config()
    print("你好阿乐 自检")
    print("配置文件：", "有" if CONFIG_PATH.exists() else "还没有，请先安装")
    print("密钥：", "已填写" if config_ready(cfg) else "未填写")
    child = cfg["child"]
    print(
        "孩子：",
        child.get("name"),
        province_label(child.get("province")),
        grade_label(int(child.get("grade") or 6)),
        semester_label(str(child.get("semester"))),
    )
    packs = list_available()
    print("课程包：", "、".join(packs) if packs else "无")
    voice = Voice(cfg)
    voice.start()
    print("播报：", "可用" if voice.tts_ready else "不可用，将只显示文字")
    print("听说：", "可用" if voice.stt_ready else "不可用，可以打字")
    return 0 if packs else 1


def _due_loop(store: Store, voice: Voice, stop: threading.Event) -> None:
    while not stop.is_set():
        for item in store.due_reminders():
            text = f"提醒：{item['text']}"
            print(f"\n阿乐：{text}\n", flush=True)
            voice.speak(text)
            store.mark_reminder_done(int(item["id"]))
        stop.wait(15)


def run_chat(*, text_only: bool = False) -> int:
    cfg = load_config()
    if not config_ready(cfg):
        print("还没有完成设置。请先双击 setup.bat。")
        return 1
    store = Store()
    tutor = Tutor(cfg, store, LLM(cfg))
    voice = Voice(cfg, enable_stt=not text_only)
    voice.start()
    child = cfg["child"]
    print("========================================")
    print("  阿乐在这儿")
    print(
        f"  {child.get('name')}  "
        f"{province_label(child.get('province'))} "
        f"{grade_label(int(child.get('grade') or 6))} "
        f"{semester_label(str(child.get('semester')))}"
    )
    print("  直接打字后回车。也可以说“你好阿乐”。")
    print("  结束请输入：退出")
    print("========================================")
    voice.speak(f"你好，我是阿乐。{child.get('name')}，我在这儿。")

    stop = threading.Event()
    reminder_thread = threading.Thread(target=_due_loop, args=(store, voice, stop), daemon=True)
    reminder_thread.start()

    typed: list[str] = []

    def _read_stdin() -> None:
        while not stop.is_set():
            try:
                line = input()
            except EOFError:
                typed.append("退出")
                return
            typed.append(line)

    reader = threading.Thread(target=_read_stdin, daemon=True)
    reader.start()

    started = time.time()
    limit = int(cfg.get("daily_minutes") or 90) * 60
    try:
        while not stop.is_set():
            if time.time() - started > limit:
                print("今天的陪伴时间到了。请休息一下眼睛。")
                voice.speak("今天先到这里，休息一下眼睛吧。")
                break
            text = ""
            if typed:
                text = typed.pop(0).strip()
            elif voice.stt_ready and not text_only:
                heard = voice.listen(3.2)
                if heard and looks_like_wake(heard):
                    rest = strip_wake(heard)
                    if rest:
                        text = rest
                    else:
                        print("阿乐：我在，你说。", flush=True)
                        voice.speak("我在，你说。")
                        text = voice.listen(6.0)
                if not text:
                    continue
            else:
                time.sleep(0.1)
                continue
            if not text:
                continue
            if text in {"退出", "再见", "quit", "/quit"}:
                print("阿乐：下次见。")
                voice.speak("下次见。")
                break
            print(f"孩子：{text}", flush=True)
            store.add_turn("user", text)
            answer, english = tutor.reply(text)
            store.add_turn("assistant", answer)
            print(f"\n阿乐：{answer}\n", flush=True)
            voice.speak(answer, english=english)
    finally:
        stop.set()
        store.close()
    return 0


def main(argv: list[str] | None = None) -> None:
    _stdio()
    ensure_dirs()
    args = parse_args(argv)
    if args.download_models:
        raise SystemExit(download_models())
    if args.setup:
        raise SystemExit(run_setup(force=True))
    if args.self_check:
        raise SystemExit(self_check())
    if not CONFIG_PATH.exists() or not config_ready():
        code = run_setup(force=True)
        if code != 0:
            raise SystemExit(code)
    raise SystemExit(run_chat(text_only=args.text_only))


if __name__ == "__main__":
    main()
