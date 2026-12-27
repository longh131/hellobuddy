"""Core helpers that do not need an API key."""

from app.config import grade_label, province_label, semester_label
from app.curriculum import list_available, load_outlines, normalize_edition
from app.library import describe_library
from app.tools import parse_reminder
from app.tutor import build_system_prompt
from app.voice import looks_like_english_request, looks_like_wake, strip_sensevoice_tags, strip_wake
from app.whitelist import allowed, normalize_domain


def test_grade_and_semester_labels() -> None:
    assert grade_label(6) == "六年级"
    assert grade_label(7) == "初一"
    assert semester_label("first") == "上学期"
    assert semester_label("second") == "下学期"


def test_curriculum_pack_exists() -> None:
    packs = list_available()
    assert "editions/math/renjiao/grade6/first" in packs
    text = load_outlines(
        {
            "child": {
                "province": "beijing",
                "grade": 6,
                "semester": "first",
                "textbooks": {"chinese": "部编", "math": "人教", "english": "人教PEP"},
            }
        }
    )
    assert "分数乘法" in text
    assert "北京" in text
    assert normalize_edition("english", "人教PEP") == "pep"
    assert normalize_edition("math", "北师大") == "beishida"
    assert province_label("shanghai") == "上海"


def test_whitelist_and_wake() -> None:
    assert normalize_domain("https://www.smartedu.cn/home") == "smartedu.cn"
    assert allowed("https://basic.smartedu.cn/", ["smartedu.cn"]) is True
    assert allowed("https://example.com", ["smartedu.cn"]) is False
    assert looks_like_wake("你好阿乐") is True
    assert strip_wake("你好阿乐，这道题我不会") == "这道题我不会"
    assert looks_like_english_request("用英语读一遍") is True
    assert strip_sensevoice_tags("<|zh|>你好") == "你好"


def test_reminder_and_prompt() -> None:
    parsed = parse_reminder("十分钟后提醒我复习分数")
    assert parsed is not None
    prompt = build_system_prompt(
        {
            "child": {
                "name": "乐乐",
                "province": "beijing",
                "grade": 6,
                "semester": "first",
                "textbooks": {"chinese": "部编", "math": "人教", "english": "人教PEP"},
            }
        }
    )
    assert "先给提示" in prompt
    assert "乐乐" in prompt
    assert "资料文件夹" in describe_library() or "可以打开" in describe_library()
