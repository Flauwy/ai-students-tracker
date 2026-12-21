from __future__ import annotations

from datetime import date
from typing import Any

from app.providers.base import SchedulingProvider


def schemas(subjects: list[str], *, schedule: bool = False) -> list[dict[str, Any]]:
    subject_property: dict[str, Any] = {
        "type": "string",
        "description": "Название дисциплины (необязательно). Только из списка допустимых значений.",
    }
    if subjects:
        subject_property["enum"] = subjects

    slot_filters = {"subject": subject_property}
    if schedule:
        slot_filters = {
            key: {"type": "string", "description": label + " включительно, ГГГГ-ММ-ДД"}
            for key, label in (("date_from", "С даты"), ("date_to", "До даты"))
        }

    cancel_key = "booking_id" if schedule else "slot_id"
    return [
        {
            "type": "function",
            "function": {
                "name": "list_disciplines",
                "description": "Доступные дисциплины Schedule, сроки занятий и номера аудиторий (room_id).",
                "parameters": {"type": "object", "properties": {}, "required": []},
            },
        },
        {
            "type": "function",
            "function": {
                "name": "list_rooms",
                "description": "Аудитории Schedule и их вместимость.",
                "parameters": {"type": "object", "properties": {}, "required": []},
            },
        },
        {
            "type": "function",
            "function": {
                "name": "whoami",
                "description": (
                    "Моё имя, роль и выбранная дисциплина." if schedule else
                    "Кто я: ФИО, группа и список дисциплин, по которым есть лабораторные."
                ),
                "parameters": {"type": "object", "properties": {}, "required": []},
            },
        },
        {
            "type": "function",
            "function": {
                "name": "list_my_labs",
                "description": "Мои лабораторные работы: дисциплина, название, дедлайн, статус сдачи и оценка.",
                "parameters": {"type": "object", "properties": {}, "required": []},
            },
        },
        {
            "type": "function",
            "function": {
                "name": "list_available_slots",
                "description": (
                    "Первые 20 свободных слотов выбранной дисциплины и общее число за период."
                    if schedule else "Свободные слоты на сдачу. Можно отфильтровать по дисциплине."
                ),
                "parameters": {
                    "type": "object",
                    "properties": slot_filters,
                    "required": [],
                },
            },
        },
        {
            "type": "function",
            "function": {
                "name": "list_my_bookings",
                "description": "На какие слоты я уже записан.",
                "parameters": {"type": "object", "properties": {}, "required": []},
            },
        },
        {
            "type": "function",
            "function": {
                "name": "book_slot",
                "description": "Записаться на слот сдачи по его slot_id из списка свободных слотов.",
                "parameters": {
                    "type": "object",
                    "properties": {
                        "slot_id": {
                            "type": "integer",
                            "description": "Номер слота из списка свободных слотов",
                        }
                    },
                    "required": ["slot_id"],
                },
            },
        },
        {
            "type": "function",
            "function": {
                "name": "cancel_booking",
                "description": f"Отменить свою запись по {cancel_key} из list_my_bookings.",
                "parameters": {
                    "type": "object",
                    "properties": {
                        cancel_key: {
                            "type": "integer",
                            "description": "Идентификатор из списка моих записей",
                        }
                    },
                    "required": [cancel_key],
                },
            },
        },
    ]


def _as_int(value: Any) -> int | None:
    if isinstance(value, bool):
        return None
    if isinstance(value, int):
        return value
    if isinstance(value, str) and value.strip().isdecimal():
        try:
            return int(value)
        except ValueError:
            return None
    return None


def _bad_args(message: str) -> dict[str, Any]:
    return {"ok": False, "code": "bad_arguments", "message": message}


async def call_tool(
    name: str, arguments: dict[str, Any] | None, *, provider: SchedulingProvider
) -> dict[str, Any]:
    if name not in provider.supported_tools:
        return {"ok": False, "code": "unknown_tool", "message": f"Инструмента «{name}» не существует."}
    args = dict(arguments or {})
    args.pop("student_id", None)
    args.pop("student", None)
    if name == "list_available_slots":
        try:
            for field in ("date_from", "date_to"):
                if field in args:
                    args[field] = date.fromisoformat(args[field]).isoformat()
        except (TypeError, ValueError):
            return _bad_args("Укажите даты в формате ГГГГ-ММ-ДД.")
        if args.get("date_from", "") > args.get("date_to", "9999-12-31"):
            return _bad_args("Начало периода позже окончания.")
        subject = args.get("subject")
        if subject is not None and not isinstance(subject, str):
            return _bad_args("Параметр subject должен быть строкой.")
    if name in {"book_slot", "cancel_booking"}:
        key = "booking_id" if name == "cancel_booking" and provider.mode == "schedule" else "slot_id"
        identifier = _as_int(args.get(key))
        if identifier is None or identifier <= 0:
            return _bad_args(f"Параметр {key} должен быть положительным целым числом.")
        args[key] = identifier
    return await provider.execute(name, args)
