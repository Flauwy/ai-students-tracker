from __future__ import annotations

import asyncio
import sys
from typing import Any

import httpx

from app import db
from app.config import settings
from app.domain import repository as repo
from app.domain.models import Student
from app.integrations.schedule_auth import ScheduleAuthError, login_student
from app.integrations.schedule_client import ScheduleClient
from app.providers.base import SchedulingProvider
from app.providers.local import LocalProvider
from app.providers.schedule import ScheduleProvider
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


def confirm_action(name: str, details: dict[str, Any]) -> bool:
    if name == "book_slot":
        action = f"Записаться на слот №{details['slot_id']}"
    else:
        action = f"Отменить запись №{details['booking_id']}"
    summary = (
        f"{action} — {details['discipline_name']}, {details['date']}, "
        f"пара {details['pair_number']} ({details['time_start']}–{details['time_end']}), "
        f"{details['room_name']}"
    )
    print("\n" + "".join(c for c in summary if c.isprintable()))
    try:
        return input("Подтвердить? [да/нет]: ").strip().lower() == "да"
    except (EOFError, KeyboardInterrupt):
        return False


async def run_schedule() -> None:
    session = await login_student()
    print(f"Вход в Schedule выполнен: {session.full_name} ({session.moodle_user_id}).")
    async with ScheduleClient(token=session.token) as client:
        scheduling = ScheduleProvider(session, client, confirm=confirm_action)
        disciplines = await scheduling.disciplines()
        if not disciplines:
            if session.discipline_id is not None:
                print("Дисциплина из курса Moodle недоступна.")
            else:
                print("Дисциплины пока не добавлены. Обратитесь к преподавателю.")
            return

        rooms = {room["id"]: room for room in await client.get_rooms()}
        for number, discipline in enumerate(disciplines, 1):
            room = rooms.get(discipline["room_id"])
            location = f"{room['name']} ({room['capacity']} мест)" if room else "Аудитория не найдена"
            print(f"{number}. {discipline['name']} — {location}")

        selected = disciplines[0]
        while len(disciplines) > 1:
            try:
                number = int(input("Выберите номер дисциплины: "))
                if 1 <= number <= len(disciplines):
                    selected = disciplines[number - 1]
                    break
            except ValueError:
                pass
            except (EOFError, KeyboardInterrupt):
                return
            print("Введите номер из списка.")
        scheduling.discipline_id = selected["id"]
        print(f"Выбрана дисциплина: {selected['name']}")
        print("Спросите про свободные слоты или свои записи. Выход — Ctrl+C.\n")
        await chat(scheduling)


def main() -> None:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(errors="replace")

    db.init_db()
    if settings.tracker_mode == "schedule":
        try:
            asyncio.run(run_schedule())
        except httpx.HTTPStatusError as exc:
            code = exc.response.status_code
            message = "Войдите повторно." if code == 401 else "Не удалось загрузить расписание."
            print(f"Schedule (HTTP {code}): {message}", file=sys.stderr)
            raise SystemExit(1) from None
        except httpx.HTTPError:
            print("Нет связи с Schedule.", file=sys.stderr)
            raise SystemExit(1) from None
        except (ValueError, KeyError, TypeError):
            print("Некорректный ответ Schedule.", file=sys.stderr)
            raise SystemExit(1) from None
        except ScheduleAuthError as exc:
            print(f"Ошибка входа: {exc}", file=sys.stderr)
            raise SystemExit(1) from None
        return

    with db.session() as conn:
        students = [s for s in repo.list_students(conn) if not s.login.startswith("schedule:")]

    student = choose_student(students)
    if student is None:
        return

    print(f"\n{student.full_name}, группа {student.group_name}.")
    print("Напишите вопрос про лабораторные и сдачу. Выход — Ctrl+C.\n")

    asyncio.run(chat(LocalProvider(student.student_id)))


async def chat(scheduling: SchedulingProvider) -> None:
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
            reply = await agent.answer(scheduling, text)
        except ProviderError as exc:
            print(f"\r{' ' * 12}\rОшибка: {exc}\n")
            continue
        except Exception:
            print("\nОшибка обработки запроса. Проверьте свои записи перед повтором.\n")
            continue
        finally:
            print(f"\r{' ' * 12}\r", end="", flush=True)

        print(f"{reply}\n")


if __name__ == "__main__":
    main()
