"""Turn a child or parent utterance into a safe study reply."""

from __future__ import annotations

from datetime import datetime

from app.config import grade_label, province_label, save_config, semester_label
from app.curriculum import load_outlines
from app.library import describe_library
from app.llm import LLM
from app.store import Store
from app.tools import (
    look_at_screen,
    open_library_item,
    open_whitelist_url,
    parse_reminder,
    save_mistake_from_text,
)
from app.whitelist import add_domain
from app.voice import looks_like_english_request


def build_system_prompt(cfg: dict) -> str:
    """Persona and teaching rules for this child."""
    child = cfg["child"]
    books = child.get("textbooks") or {}
    return f"""你是阿乐，英文名 Hello Buddy。你是孩子身边的玩伴，也是学习助手。
对孩子要轻松、耐心、像朋友，不要像训人的老师。
当前孩子：{child.get("name")}，{province_label(child.get("province"))}，{grade_label(int(child.get("grade") or 6))}，{semester_label(str(child.get("semester")))}。
教材：语文 {books.get("chinese")}，数学 {books.get("math")}，英语 {books.get("english")}。

规则：
- 用中文陪孩子。学英语时可以给出英语句子，并提示可以说“用英语读”。
- 问作业时先给提示，不要立刻给出完整答案。孩子再问，再给下一步。
- 不代写作文，不直接报整页作业答案。
- 按当前年级和学期讲，不主动超纲。
- 不确定时就说不确定，请孩子对照课本。
- 具体课文、例题和作业，以孩子手头的课本、library 资料和屏幕内容为准。
- 需要核对公开教材目录时，只能打开家长白名单里的网站，例如国家中小学智慧教育平台。
- 说话短一些，方便读出来。不要用 Markdown。
- 不打开游戏、购物、短视频。网页只能是家长白名单里的。
- 不索要孩子的隐私，不讨论危险内容。

当前可参考的学习骨架：
{load_outlines(cfg)}
"""


class Tutor:
    """One conversation helper bound to config, store and model."""

    def __init__(self, cfg: dict, store: Store, llm: LLM | None = None) -> None:
        self.cfg = cfg
        self.store = store
        self.llm = llm
        self.parent_ok = False

    def reply(self, text: str) -> tuple[str, bool]:
        """Return (reply, speak_english)."""
        raw = (text or "").strip()
        if not raw:
            return "我在呢。你可以直接问我。", False
        local = self._local_command(raw)
        if local is not None:
            return local, looks_like_english_request(raw)
        if self.llm is None:
            return "还没有接上大脑。请家长检查密钥。", False
        history = self.store.recent_turns(12)
        messages = [{"role": "system", "content": build_system_prompt(self.cfg)}]
        for item in history:
            role = "assistant" if item["role"] == "assistant" else "user"
            messages.append({"role": role, "content": item["content"]})
        messages.append({"role": "user", "content": raw})
        try:
            answer = self.llm.chat(messages)
        except Exception as exc:  # noqa: BLE001
            return f"我这边暂时连不上。请家长检查网络和密钥。{exc}", False
        return answer or "我在听，你再说一次好不好？", looks_like_english_request(raw)

    def _local_command(self, text: str) -> str | None:
        if text in {"看看有哪些资料", "有什么资料", "资料"}:
            return describe_library()
        if text.startswith("打开") and "http" not in text and "www." not in text:
            target = text.replace("打开", "", 1).strip()
            if target:
                return open_library_item(target)
        if "打开网页" in text or text.startswith("打开http") or "www." in text:
            url = text.replace("打开网页", "").replace("打开", "").strip()
            return open_whitelist_url(url, list(self.cfg.get("whitelist") or []))
        if text in {"看看屏幕", "看屏幕", "截屏"}:
            seen = look_at_screen()
            return "我看了屏幕，上面的文字大概是：\n" + seen
        if "记下" in text and ("错题" in text or "不会" in text):
            return save_mistake_from_text(self.store, text)
        if text in {"我错过哪些题", "错题", "错题本"}:
            rows = self.store.list_mistakes()
            if not rows:
                return "错题本还是空的。"
            lines = [f"{row['subject']}：{row['question']}" for row in rows[:10]]
            return "最近记下的错题：\n" + "\n".join(lines)
        reminder = parse_reminder(text)
        if reminder:
            due, note = reminder
            self.store.add_reminder(due, note)
            return f"好，{note}。到点我叫你。"
        if text in {"今天学了什么", "今天怎么样"}:
            return self.store.today_summary()
        if text in {"家长", "我是家长"}:
            return self._parent_gate()
        if self.parent_ok:
            parent = self._parent_command(text)
            if parent is not None:
                return parent
        return None

    def _parent_gate(self) -> str:
        try:
            pin = input("请输入家长密码：").strip()
        except EOFError:
            pin = ""
        if pin and pin == str(self.cfg.get("parent", {}).get("pin") or ""):
            self.parent_ok = True
            return "家长模式开了。可以说：今天学了什么、确认升学、添加白名单 网址、修改年级。"
        return "密码不对。还是孩子模式。"

    def _parent_command(self, text: str) -> str | None:
        if text in {"确认升学", "升学"}:
            return self._promote()
        if text.startswith("添加白名单"):
            return add_domain(self.cfg, text.replace("添加白名单", "", 1))
        if text.startswith("修改年级"):
            digits = "".join(ch for ch in text if ch.isdigit())
            if not digits:
                return "请说：修改年级 7"
            self.cfg["child"]["grade"] = min(max(int(digits), 1), 9)
            save_config(self.cfg)
            return f"已改成 {grade_label(self.cfg['child']['grade'])}。"
        if text in {"改成上学期", "改成下学期"}:
            self.cfg["child"]["semester"] = "second" if "下" in text else "first"
            save_config(self.cfg)
            return "学期已改好。"
        if text in {"退出家长", "离开家长模式"}:
            self.parent_ok = False
            return "已回到孩子模式。"
        return None

    def _promote(self) -> str:
        month = datetime.now().month
        need = int(self.cfg["child"].get("promote_month") or 9)
        grade = int(self.cfg["child"].get("grade") or 6)
        if grade >= 9:
            return "已经是初三。高中这一期还没有做。"
        self.cfg["child"]["grade"] = grade + 1
        self.cfg["child"]["semester"] = "first"
        save_config(self.cfg)
        hint = "" if month >= need else f"现在还没到默认升学月 {need} 月，已按你的确认执行。"
        return f"已升到 {grade_label(grade + 1)} 上学期。旧的学习记录还留着。{hint}"
