from __future__ import annotations

import sqlite3
from datetime import datetime

from app.domain import repository as repo
from app.domain.models import BookingOutcome


def _now() -> str:
    return datetime.now().strftime("%Y-%m-%d %H:%M")


def student_profile(conn: sqlite3.Connection, student_id: int) -> dict | None:
    student = repo.get_student(conn, student_id)
    if student is None:
        return None
    return {
        "student_id": student.student_id,
        "full_name": student.full_name,
        "group_name": student.group_name,
        "login": student.login,
    }


def student_labs(conn: sqlite3.Connection, student_id: int) -> list[dict]:
    return [
        {
            "lab_id": lab.lab_id,
            "subject": lab.subject,
            "title": lab.title,
            "deadline": lab.deadline,
            "status": lab.status,
            "grade": lab.grade,
            "overdue": lab.status != "сдано" and lab.deadline < _now(),
        }
        for lab in repo.list_labs_for_student(conn, student_id)
    ]


def subjects(conn: sqlite3.Connection) -> list[str]:
    return repo.list_subjects(conn)


def free_slots(conn: sqlite3.Connection, subject: str | None = None) -> list[dict]:
    return [
        {
            "slot_id": slot.slot_id,
            "lab_id": slot.lab_id,
            "subject": slot.subject,
            "lab_title": slot.lab_title,
            "date_time": slot.date_time,
            "room": slot.room,
        }
        for slot in repo.list_free_slots(conn, subject)
    ]


def my_bookings(conn: sqlite3.Connection, student_id: int) -> list[dict]:
    return [
        {
            "slot_id": slot.slot_id,
            "lab_id": slot.lab_id,
            "subject": slot.subject,
            "lab_title": slot.lab_title,
            "date_time": slot.date_time,
            "room": slot.room,
        }
        for slot in repo.list_slots_for_student(conn, student_id)
    ]


def book_slot(conn: sqlite3.Connection, student_id: int, slot_id: int) -> BookingOutcome:
    conn.execute("BEGIN IMMEDIATE")
    try:
        found = repo.get_slot(conn, slot_id)
        if found is None:
            conn.rollback()
            return BookingOutcome(
                False, "slot_not_found", f"Слота с номером {slot_id} не существует."
            )

        slot, is_booked, booked_by = found

        if is_booked:
            if booked_by == student_id:
                conn.commit()
                return BookingOutcome(True, "already_booked", "Вы уже записаны на этот слот.", slot)
            conn.rollback()
            return BookingOutcome(
                False, "slot_taken", "Этот слот уже занят другим студентом.", slot
            )

        if slot.date_time < _now():
            conn.rollback()
            return BookingOutcome(False, "slot_in_past", "Этот слот уже прошёл.", slot)

        lab = repo.get_lab(conn, slot.lab_id)
        if lab is not None and lab["deadline"] < _now():
            conn.rollback()
            return BookingOutcome(
                False, "deadline_passed", "Дедлайн по этой лабораторной уже прошёл.", slot
            )

        if not repo.claim_slot(conn, slot_id, student_id):
            conn.rollback()
            return BookingOutcome(
                False, "slot_taken", "Слот только что занял другой студент.", slot
            )

        repo.mark_lab_booked(conn, student_id, slot.lab_id)
        conn.commit()
        return BookingOutcome(True, "booked", "Запись создана.", slot)
    except Exception:
        conn.rollback()
        raise


def cancel_booking(conn: sqlite3.Connection, student_id: int, slot_id: int) -> BookingOutcome:
    conn.execute("BEGIN IMMEDIATE")
    try:
        found = repo.get_slot(conn, slot_id)
        if found is None:
            conn.rollback()
            return BookingOutcome(
                False, "slot_not_found", f"Слота с номером {slot_id} не существует."
            )

        slot, is_booked, booked_by = found
        if not is_booked or booked_by != student_id:
            conn.rollback()
            return BookingOutcome(False, "not_owner", "Этот слот записан не за вами.", slot)

        repo.release_slot(conn, slot_id, student_id)
        repo.mark_lab_not_booked(conn, student_id, slot.lab_id)
        conn.commit()
        return BookingOutcome(True, "cancelled", "Запись отменена.", slot)
    except Exception:
        conn.rollback()
        raise
