from __future__ import annotations

import asyncio
import sys

from app import db
from app.config import settings
from app.integrations.schedule_auth import ScheduleAuthError, login_student
from app.domain import repository as repo
from app.domain.models import Student
from app.providers.local import LocalProvider
from app.llm import agent
from app.llm.provider import ProviderError


def choose_student(students: list[Student]) -> Student | None:
    print("Кто вы?")
    for item in students:
        print(f"  {item.student_id}  {item.login:<8} {item.full_name}, {item.group_name}")

    while True:
        try:
            raw = input("Номер или логин: ").strip().lower()
        except (EOFError, KeyboardInterrupt):
            print()
            return None
        if not raw:
            continue

        for item in students:
            if raw == str(item.student_id) or raw == item.login:
                return item
        print("Такого студента нет, попробуйте ещё раз.")


def main() -> None:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(errors="replace")

    db.init_db()
    if settings.tracker_mode == "schedule":
        try:
            session = asyncio.run(login_student())
        except ScheduleAuthError as exc:
            print(f"Ошибка входа: {exc}", file=sys.stderr)
            raise SystemExit(1) from None
        print(f"Вход в Schedule выполнен: {session.full_name} ({session.moodle_user_id}).")
        return

    with db.session() as conn:
        students = [s for s in repo.list_students(conn) if not s.login.startswith("schedule:")]

    student = choose_student(students)
    if student is None:
        return

    print(f"\n{student.full_name}, группа {student.group_name}.")
    print("Напишите вопрос про лабораторные и сдачу. Выход — Ctrl+C.\n")

    scheduling = LocalProvider(student.student_id)
    while True:
        try:
            text = input("Вы: ").strip()
        except (EOFError, KeyboardInterrupt):
            print("\nПока.")
            return

        if not text:
            continue

        print("Думаю…", end="", flush=True)
        try:
            reply = asyncio.run(agent.answer(scheduling, text))
        except (ProviderError, ValueError) as exc:
            print(f"\r{' ' * 12}\rОшибка: {exc}\n")
            continue
        except Exception as exc:
            print(f"\r{' ' * 12}\rОшибка: {exc}\n")
            continue
        finally:
            print(f"\r{' ' * 12}\r", end="", flush=True)

        print(f"{reply}\n")


if __name__ == "__main__":
    main()
