from __future__ import annotations

import sqlite3
from uuid import uuid4

from app.domain.models import LabStatus, Slot, Student


def _student(row: sqlite3.Row) -> Student:
    return Student(
        student_id=row["student_id"],
        full_name=row["full_name"],
        group_name=row["group_name"],
        login=row["login"],
    )


def _slot(row: sqlite3.Row) -> Slot:
    return Slot(
        slot_id=row["slot_id"],
        lab_id=row["lab_id"],
        subject=row["subject"],
        lab_title=row["lab_title"],
        date_time=row["date_time"],
        room=row["room"],
    )


def get_student(conn: sqlite3.Connection, student_id: int) -> Student | None:
    row = conn.execute(
        "SELECT student_id, full_name, group_name, login FROM students WHERE student_id = ?",
        (student_id,),
    ).fetchone()
    return _student(row) if row else None


def get_student_by_login(conn: sqlite3.Connection, login: str) -> Student | None:
    row = conn.execute(
        "SELECT student_id, full_name, group_name, login FROM students WHERE login = ? AND moodle_user_id IS NULL",
        (login.strip().lower(),),
    ).fetchone()
    return _student(row) if row else None


def list_students(conn: sqlite3.Connection) -> list[Student]:
    rows = conn.execute(
        "SELECT student_id, full_name, group_name, login FROM students WHERE moodle_user_id IS NULL ORDER BY student_id"
    ).fetchall()
    return [_student(r) for r in rows]


def resolve_schedule_student(conn: sqlite3.Connection, moodle_user_id: str, full_name: str) -> int:
    legacy = conn.execute(
        """
        UPDATE students SET moodle_user_id = ?, full_name = ?
        WHERE login = ? AND moodle_user_id IS NULL
          AND NOT EXISTS (SELECT 1 FROM students WHERE moodle_user_id = ?)
        RETURNING student_id
        """,
        (moodle_user_id, full_name, f"schedule:{moodle_user_id}", moodle_user_id),
    ).fetchone()
    if legacy is not None:
        return legacy["student_id"]

    conn.execute(
        """
        INSERT INTO students (moodle_user_id, full_name, group_name, login)
        VALUES (?, ?, '', ?)
        ON CONFLICT(moodle_user_id) DO UPDATE SET full_name = excluded.full_name
        WHERE students.full_name <> excluded.full_name
        """,
        (moodle_user_id, full_name, f"schedule:{uuid4().hex}"),
    )
    row = conn.execute(
        "SELECT student_id FROM students WHERE moodle_user_id = ?", (moodle_user_id,)
    ).fetchone()
    return row["student_id"]


def list_labs_for_student(conn: sqlite3.Connection, student_id: int) -> list[LabStatus]:
    rows = conn.execute(
        """
        SELECT l.lab_id, l.subject, l.title, l.deadline, sl.status, sl.grade
        FROM student_labs sl
        JOIN labs l ON l.lab_id = sl.lab_id
        WHERE sl.student_id = ?
        ORDER BY l.deadline
        """,
        (student_id,),
    ).fetchall()
    return [
        LabStatus(
            lab_id=r["lab_id"],
            subject=r["subject"],
            title=r["title"],
            deadline=r["deadline"],
            status=r["status"],
            grade=r["grade"],
        )
        for r in rows
    ]


def get_lab(conn: sqlite3.Connection, lab_id: int) -> sqlite3.Row | None:
    return conn.execute("SELECT * FROM labs WHERE lab_id = ?", (lab_id,)).fetchone()


def list_subjects(conn: sqlite3.Connection) -> list[str]:
    rows = conn.execute("SELECT DISTINCT subject FROM labs ORDER BY subject").fetchall()
    return [r["subject"] for r in rows]


def get_slot(conn: sqlite3.Connection, slot_id: int) -> tuple[Slot, int, int | None] | None:
    row = conn.execute(
        """
        SELECT s.slot_id, s.lab_id, s.date_time, s.room, s.is_booked,
               s.booked_by_student_id, l.subject, l.title AS lab_title
        FROM slots s
        JOIN labs l ON l.lab_id = s.lab_id
        WHERE s.slot_id = ?
        """,
        (slot_id,),
    ).fetchone()
    if not row:
        return None
    return _slot(row), row["is_booked"], row["booked_by_student_id"]


def list_free_slots(conn: sqlite3.Connection, subject: str | None = None) -> list[Slot]:
    sql = """
        SELECT s.slot_id, s.lab_id, s.date_time, s.room, l.subject, l.title AS lab_title
        FROM slots s
        JOIN labs l ON l.lab_id = s.lab_id
        WHERE s.is_booked = 0
    """
    params: tuple = ()
    if subject:
        sql += " AND lower(l.subject) = lower(?)"
        params = (subject.strip(),)
    sql += " ORDER BY s.date_time"
    return [_slot(r) for r in conn.execute(sql, params).fetchall()]


def list_slots_for_student(conn: sqlite3.Connection, student_id: int) -> list[Slot]:
    rows = conn.execute(
        """
        SELECT s.slot_id, s.lab_id, s.date_time, s.room, l.subject, l.title AS lab_title
        FROM slots s
        JOIN labs l ON l.lab_id = s.lab_id
        WHERE s.booked_by_student_id = ?
        ORDER BY s.date_time
        """,
        (student_id,),
    ).fetchall()
    return [_slot(r) for r in rows]


def claim_slot(conn: sqlite3.Connection, slot_id: int, student_id: int) -> bool:
    cur = conn.execute(
        """
        UPDATE slots
        SET is_booked = 1, booked_by_student_id = ?
        WHERE slot_id = ? AND is_booked = 0
        """,
        (student_id, slot_id),
    )
    return cur.rowcount == 1


def release_slot(conn: sqlite3.Connection, slot_id: int, student_id: int) -> bool:
    cur = conn.execute(
        """
        UPDATE slots
        SET is_booked = 0, booked_by_student_id = NULL
        WHERE slot_id = ? AND booked_by_student_id = ?
        """,
        (slot_id, student_id),
    )
    return cur.rowcount == 1


def mark_lab_booked(conn: sqlite3.Connection, student_id: int, lab_id: int) -> None:
    conn.execute(
        """
        INSERT INTO student_labs (student_id, lab_id, status, grade)
        VALUES (?, ?, 'записан', NULL)
        ON CONFLICT(student_id, lab_id) DO UPDATE SET status = 'записан'
        WHERE student_labs.status != 'сдано'
        """,
        (student_id, lab_id),
    )


def mark_lab_not_booked(conn: sqlite3.Connection, student_id: int, lab_id: int) -> None:
    conn.execute(
        """
        UPDATE student_labs SET status = 'не сдано'
        WHERE student_id = ? AND lab_id = ? AND status = 'записан'
        """,
        (student_id, lab_id),
    )


def list_chat_messages(
    conn: sqlite3.Connection, student_id: int, limit: int
) -> list[dict[str, str]]:
    rows = conn.execute(
        """
        SELECT role, content FROM chat_messages
        WHERE student_id = ?
        ORDER BY id DESC LIMIT ?
        """,
        (student_id, limit),
    ).fetchall()
    return [dict(row) for row in reversed(rows)]
