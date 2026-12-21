from __future__ import annotations

import sqlite3
from collections.abc import Iterator
from contextlib import contextmanager
from datetime import datetime, timedelta
from pathlib import Path

from app.config import BASE_DIR, settings

SCHEMA_PATH = BASE_DIR / "schema.sql"


def connect(db_path: Path | None = None) -> sqlite3.Connection:
    path = db_path or settings.db_path
    path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(path, timeout=10)
    conn.row_factory = sqlite3.Row
    conn.isolation_level = None
    conn.execute("PRAGMA journal_mode = WAL")
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


@contextmanager
def session(db_path: Path | None = None) -> Iterator[sqlite3.Connection]:
    conn = connect(db_path)
    try:
        yield conn
        if conn.in_transaction:
            conn.commit()
    except Exception:
        if conn.in_transaction:
            conn.rollback()
        raise
    finally:
        conn.close()


def now_str() -> str:
    return datetime.now().strftime("%Y-%m-%d %H:%M")


def _at(days: int, hour: int, minute: int = 0) -> str:
    moment = datetime.now() + timedelta(days=days)
    return moment.replace(hour=hour, minute=minute, second=0, microsecond=0).strftime(
        "%Y-%m-%d %H:%M"
    )


def init_db(db_path: Path | None = None, *, seed_demo: bool = True) -> None:
    with session(db_path) as conn:
        conn.executescript(SCHEMA_PATH.read_text(encoding="utf-8"))
        conn.execute("BEGIN IMMEDIATE")
        columns = {row["name"] for row in conn.execute("PRAGMA table_info(students)")}
        if "moodle_user_id" not in columns:
            conn.execute("ALTER TABLE students ADD COLUMN moodle_user_id TEXT")
        conn.execute(
            "CREATE UNIQUE INDEX IF NOT EXISTS idx_students_moodle_id ON students(moodle_user_id)"
        )
        if seed_demo and conn.execute("SELECT COUNT(*) AS n FROM students").fetchone()["n"] == 0:
            _seed(conn)


def _seed(conn: sqlite3.Connection) -> None:
    conn.executemany(
        "INSERT INTO students (student_id, full_name, group_name, login) VALUES (?, ?, ?, ?)",
        [
            (1, "Иван Иванов", "РИ-210001", "ivan"),
            (2, "Мария Петрова", "РИ-210001", "maria"),
            (3, "Пётр Сидоров", "РИ-210002", "petr"),
        ],
    )

    conn.executemany(
        "INSERT INTO labs (lab_id, subject, title, deadline) VALUES (?, ?, ?, ?)",
        [
            (101, "Архитектура ИС", "Лабораторная 1: REST API", _at(10, 23, 59)),
            (102, "Архитектура ИС", "Лабораторная 2: Docker и микросервисы", _at(20, 23, 59)),
            (103, "Машинное обучение", "Лабораторная 1: Классификация данных", _at(5, 23, 59)),
        ],
    )

    conn.executemany(
        "INSERT INTO student_labs (student_id, lab_id, status, grade) VALUES (?, ?, ?, ?)",
        [
            (1, 101, "сдано", 5),
            (1, 102, "не сдано", None),
            (1, 103, "записан", None),
            (2, 101, "сдано", 4),
            (2, 102, "не сдано", None),
            (2, 103, "не сдано", None),
            (3, 101, "не сдано", None),
        ],
    )

    conn.executemany(
        "INSERT INTO slots (lab_id, date_time, room, is_booked, booked_by_student_id) VALUES (?, ?, ?, ?, ?)",
        [
            (101, _at(2, 14, 0), "Ауд. 402", 0, None),
            (101, _at(2, 15, 30), "Ауд. 402", 0, None),
            (102, _at(4, 10, 0), "Ауд. 315", 0, None),
            (102, _at(7, 16, 0), "Ауд. 315", 0, None),
            (103, _at(1, 16, 0), "Ауд. 210", 1, 1),
            (103, _at(6, 12, 0), "Ауд. 210", 0, None),
        ],
    )


if __name__ == "__main__":
    init_db()
    print(f"БД инициализирована: {settings.db_path}")
