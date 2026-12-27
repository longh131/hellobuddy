"""First-run questions for non-technical parents."""

from __future__ import annotations

from app.config import config_ready, load_config, save_config
from app.paths import CONFIG_PATH


def _ask(prompt: str, default: str = "") -> str:
    suffix = f"（直接回车 = {default}）" if default else ""
    try:
        value = input(f"{prompt}{suffix}：").strip()
    except EOFError:
        value = ""
    return value or default


def run_setup(*, force: bool = False) -> int:
    """Ask for key, child profile and parent PIN. Return 0 when saved."""
    cfg = load_config()
    if config_ready(cfg) and CONFIG_PATH.exists() and not force:
        print("已经设置过了。若要重填，可再次运行安装并选择重新设置。")
        return 0

    print()
    print("======== 你好阿乐 首次设置 ========")
    print("请家长来填。孩子可以在旁边看，但密钥和密码请家长保管。")
    print()
    print("1）DeepSeek 密钥")
    print("   打开 https://platform.deepseek.com 创建后粘贴到这里。")
    key = _ask("请粘贴密钥", str(cfg["llm"].get("api_key") or ""))
    if not key:
        print("没有密钥就无法对话。")
        return 1

    print()
    print("2）孩子档案")
    name = _ask("孩子怎么称呼", str(cfg["child"].get("name") or "小朋友"))
    grade = _ask("当前年级，六年级填 6，初一填 7", str(cfg["child"].get("grade") or 6))
    semester_raw = _ask("学期：填 上 或 下", "上" if cfg["child"].get("semester") != "second" else "下")
    province = _ask("省份拼音，北京填 beijing", str(cfg["child"].get("province") or "beijing"))
    chinese = _ask("语文教材", str(cfg["child"]["textbooks"].get("chinese") or "部编"))
    math = _ask("数学教材", str(cfg["child"]["textbooks"].get("math") or "人教"))
    english = _ask("英语教材", str(cfg["child"]["textbooks"].get("english") or "人教PEP"))

    print()
    print("3）家长密码")
    print("   以后改年级、加网站、确认升学时要用。不要告诉孩子。")
    pin = _ask("请设置家长密码", str(cfg["parent"].get("pin") or "1234"))

    try:
        grade_n = int(grade)
    except ValueError:
        grade_n = 6
    cfg["llm"]["api_key"] = key
    cfg["child"]["name"] = name
    cfg["child"]["grade"] = min(max(grade_n, 1), 9)
    cfg["child"]["semester"] = "second" if semester_raw in {"下", "下学期", "second"} else "first"
    cfg["child"]["province"] = province or "beijing"
    cfg["child"]["textbooks"] = {"chinese": chinese, "math": math, "english": english}
    cfg["parent"]["pin"] = pin or "1234"
    save_config(cfg)
    print()
    print(f"设置完成。孩子档案已保存到本机：{CONFIG_PATH}")
    return 0
