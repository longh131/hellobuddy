"""Tutor local commands without calling the network."""

from app.store import Store
from app.tutor import Tutor


def test_local_library_and_mistakes(tmp_path, monkeypatch) -> None:
    monkeypatch.setattr("app.store.DB_PATH", tmp_path / "t.db")
    store = Store()
    tutor = Tutor(
        {
            "child": {
                "name": "乐乐",
                "grade": 6,
                "semester": "first",
                "province": "beijing",
                "textbooks": {},
            },
            "parent": {"pin": "9999"},
            "whitelist": ["smartedu.cn"],
        },
        store,
        llm=None,
    )
    text, _ = tutor.reply("看看有哪些资料")
    assert "资料" in text
    text, _ = tutor.reply("记下这道数学错题 分数乘法")
    assert "记下了" in text
    text, _ = tutor.reply("我错过哪些题")
    assert "分数乘法" in text
    store.close()
