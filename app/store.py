"""Local SQLite store for chat, mistakes, reminders and daily notes."""

from __future__ import annotations

import sqlite3
from datetime import datetime
from typing import Any

from app.paths import DB_PATH, ensure_dirs


def _now() -> str:
    return datetime.now().astimezone().isoformat(timespec="seconds")


class Store:
    """Tiny local database. Nothing here is uploaded with the open-source repo."""

    def __init__(self) -> None:
        ensure_dirs()
        self._db = sqlite3.connect(DB_PATH)
        self._db.row_factory = sqlite3.Row
        self._init()

    def _init(self) -> None:
        self._db.executescript(
            """
            CREATE TABLE IF NOT EXISTS turns (
                id INTEGER PRIMARY KEY,
                created_at TEXT NOT NULL,
                role TEXT NOT NULL,
                content TEXT NOT NULL
            );
            CREATE TABLE IF NOT EXISTS mistakes (
                id INTEGER PRIMARY KEY,
                created_at TEXT NOT NULL,
                subject TEXT NOT NULL,
                question TEXT NOT NULL,
                note TEXT NOT NULL
            );
            CREATE TABLE IF NOT EXISTS reminders (
                id INTEGER PRIMARY KEY,
                due_at TEXT NOT NULL,
                text TEXT NOT NULL,
                done INTEGER NOT NULL DEFAULT 0
            );
            CREATE TABLE IF NOT EXISTS kv (
                key TEXT PRIMARY KEY,
                value TEXT NOT NULL
            );
            """
        )
        self._db.commit()

    def add_turn(self, role: str, content: str) -> None:
        self._db.execute(
            "INSERT INTO turns(created_at, role, content) VALUES (?, ?, ?)",
            (_now(), role, content),
        )
        self._db.commit()

    def recent_turns(self, limit: int = 12) -> list[dict[str, str]]:
        rows = self._db.execute(
            "SELECT role, content FROM turns ORDER BY id DESC LIMIT ?",
            (limit,),
        ).fetchall()
        return [{"role": row["role"], "content": row["content"]} for row in reversed(rows)]

    def add_mistake(self, subject: str, question: str, note: str) -> None:
        self._db.execute(
            "INSERT INTO mistakes(created_at, subject, question, note) VALUES (?, ?, ?, ?)",
            (_now(), subject, question, note),
        )
        self._db.commit()

    def list_mistakes(self, limit: int = 20) -> list[dict[str, Any]]:
        rows = self._db.execute(
            "SELECT created_at, subject, question, note FROM mistakes ORDER BY id DESC LIMIT ?",
            (limit,),
        ).fetchall()
        return [dict(row) for row in rows]

    def add_reminder(self, due_at: str, text: str) -> None:
        self._db.execute(
            "INSERT INTO reminders(due_at, text, done) VALUES (?, ?, 0)",
            (due_at, text),
        )
        self._db.commit()

    def due_reminders(self, now: str | None = None) -> list[dict[str, Any]]:
        stamp = now or _now()
        rows = self._db.execute(
            "SELECT id, due_at, text FROM reminders WHERE done = 0 AND due_at <= ? ORDER BY id",
            (stamp,),
        ).fetchall()
        return [dict(row) for row in rows]

    def mark_reminder_done(self, reminder_id: int) -> None:
        self._db.execute("UPDATE reminders SET done = 1 WHERE id = ?", (reminder_id,))
        self._db.commit()

    def set_kv(self, key: str, value: str) -> None:
        self._db.execute(
            "INSERT INTO kv(key, value) VALUES (?, ?) ON CONFLICT(key) DO UPDATE SET value = excluded.value",
            (key, value),
        )
        self._db.commit()

    def get_kv(self, key: str, default: str = "") -> str:
        row = self._db.execute("SELECT value FROM kv WHERE key = ?", (key,)).fetchone()
        return str(row["value"]) if row else default

    def today_summary(self) -> str:
        day = datetime.now().astimezone().date().isoformat()
        turns = self._db.execute(
            "SELECT COUNT(*) AS n FROM turns WHERE created_at LIKE ? AND role = 'user'",
            (f"{day}%",),
        ).fetchone()["n"]
        mistakes = self._db.execute(
            "SELECT COUNT(*) AS n FROM mistakes WHERE created_at LIKE ?",
            (f"{day}%",),
        ).fetchone()["n"]
        return f"今天孩子问了 {turns} 次，新记下错题 {mistakes} 道。"

    def close(self) -> None:
        self._db.close()
